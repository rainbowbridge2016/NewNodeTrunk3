# -*- coding: utf-8 -*-
__author__ = 'Rainbow'

import platform
import networkx as nx
import copy
import getdb
from colorama import init, Fore, Back, Style

# 初始化 colorama
init(autoreset=True)

# 定义颜色常量，让代码更易读
COLOR_HIGHLIGHT = Fore.GREEN + Style.BRIGHT
COLOR_WARNING = Fore.RED + Style.BRIGHT
COLOR_INFO = Fore.CYAN + Style.BRIGHT
COLOR_BG = Back.BLACK


def print_color(text: str, color: str = COLOR_INFO, end: str = '\n'):
    """一个简单的彩色打印函数，替代 scprint"""
    print(color + text, end=end)


# ---
# 核心业务逻辑类
# ---

class NetworkTopology:
    """封装网络拓扑管理和路由计算的类"""

    def __init__(self, db_config: dict):
        self.db_config = db_config
        self.graphs = []
        self.finger = -1
        self.original_nodes = []

    def load_initial_topology(self, user_choices: dict):
        """从数据库加载数据并构建初始拓扑图"""
        print_color('正在从数据库加载数据并构建拓扑图，请稍候...', COLOR_INFO)

        if user_choices['uandn'] in ['u', 'U']:
            sql = f"""
                SELECT DISTINCT A.起始端名称, A.对端名称, MAX(A.光缆长度) AS 最长距离
                FROM (
                    SELECT DISTINCT 起始端名称, 对端名称, 唯一标识, 光缆长度 FROM {self.db_config['table_name']}
                    WHERE 光缆长度 IS NOT NULL AND 光缆长度 <> 0
                    UNION ALL
                    SELECT DISTINCT 对端名称, 起始端名称, 唯一标识, 光缆长度 FROM {self.db_config['table_name']}
                    WHERE 光缆长度 IS NOT NULL AND 光缆长度 <> 0
                ) AS A
                GROUP BY A.起始端名称, A.对端名称
                ORDER BY A.起始端名称, A.对端名称;
            """
        else:
            sql = f"""
                SELECT DISTINCT A.起始端名称, A.对端名称, MAX(A.光缆长度) AS 最长距离
                FROM (
                    SELECT DISTINCT 起始端名称, 对端名称, 唯一标识, 光缆长度 FROM {self.db_config['table_name']}
                    WHERE (唯一标识 <> '{user_choices['withoutid'][0]}' AND 唯一标识 <> '{user_choices['withoutid'][1]}')
                    AND 对应芯数 >= {user_choices['fiber']} AND 占用率 <= {user_choices['rate']}
                    AND (资源可用状态 = '{user_choices['yesorno']}' OR 资源可用状态 IS NULL)
                    AND (光缆长度 IS NOT NULL AND 光缆长度 <> 0)
                    UNION ALL
                    SELECT DISTINCT 对端名称, 起始端名称, 唯一标识, 光缆长度 FROM {self.db_config['table_name']}
                    WHERE (唯一标识 <> '{user_choices['withoutid'][0]}' AND 唯一标识 <> '{user_choices['withoutid'][1]}')
                    AND 对应芯数 >= {user_choices['fiber']} AND 占用率 <= {user_choices['rate']}
                    AND (资源可用状态 = '{user_choices['yesorno']}' OR 资源可用状态 IS NULL)
                    AND (光缆长度 IS NOT NULL AND 光缆长度 <> 0)
                ) AS A
                GROUP BY A.起始端名称, A.对端名称
                ORDER BY A.起始端名称, A.对端名称;
            """
        rows = getdb.get_data_from_db(
            sql,
            dbname="nodetrunk201803",
            username="postgres",
            passwd="000000",
            hostip="127.0.0.1",
            portnum="5432"
        )
        if not rows:
            print_color('无法从数据库获取数据，程序退出。', COLOR_WARNING)
            return

        unique_rows = list(set(tuple(sorted(r[:-1]) + [r[-1]]) for r in rows))
        unique_rows.sort()

        initial_graph = nx.Graph()
        initial_graph.add_weighted_edges_from(unique_rows)
        self.graphs.append(initial_graph)
        self.finger = 0

    def get_current_graph(self) -> nx.Graph:
        """返回当前正在操作的拓扑图"""
        if not self.graphs:
            print_color("错误：拓扑图尚未初始化。", COLOR_WARNING)
            return None
        return self.graphs[self.finger]

    def _add_distance_to_paths(self, paths: list) -> list:
        """为路径添加总距离信息，不修改原始路径"""
        current_graph = self.get_current_graph()
        if not current_graph:
            return []

        paths_with_dist = []
        for path in paths:
            temp_path = list(path)
            total_distance = 0
            is_valid_path = True
            for u, v in zip(path, path[1:]):
                try:
                    distance = current_graph.get_edge_data(u, v)['weight']
                    total_distance += distance
                    temp_path.insert(temp_path.index(v), distance)
                except (KeyError, ValueError):
                    print_color(f"警告：无法获取节点 {u} 和 {v} 之间的距离。", COLOR_WARNING)
                    is_valid_path = False
                    break
            if is_valid_path:
                temp_path.append(total_distance)
                paths_with_dist.append(temp_path)
        return paths_with_dist

    def find_routes_between_nodes(self, start_node: str, end_node: str):
        """查找并显示两个节点间的最短路由"""
        current_graph = self.get_current_graph()
        if not current_graph:
            return

        print_color(f"\n查询从 {start_node} 到 {end_node} 的路由...", COLOR_INFO)
        
        # 1. 最短距离路径
        try:
            shortest_dist_paths = list(nx.all_shortest_paths(current_graph, start_node, end_node, weight='weight'))
            self._display_paths_with_distance(self._add_distance_to_paths(shortest_dist_paths), '最短距离')
        except nx.NetworkXNoPath:
            print_color(f"警告：从 {start_node} 到 {end_node} 没有可用的最短距离路由。", COLOR_WARNING)

        # 2. 最短跳数路径
        try:
            shortest_hop_paths = list(nx.all_shortest_paths(current_graph, start_node, end_node))
            self._display_paths_with_hops_and_dist(self._add_distance_to_paths(shortest_hop_paths), '最短跳数')
        except nx.NetworkXNoPath:
            print_color(f"警告：从 {start_node} 到 {end_node} 没有可用的最短跳数路由。", COLOR_WARNING)

    def _display_paths_with_distance(self, paths: list, path_type: str):
        """格式化并显示突出距离信息的路径"""
        if not paths:
            return

        print_color('---------------------------------')
        print_color(f"以下是所有 {path_type} 路由:")
        
        # 按照总距离排序，如果距离相等则按路径名排序
        paths.sort(key=lambda p: (p[-1], ' '.join(str(n) for n in p[:-1])))

        for i, path in enumerate(paths):
            path_info_str = f"[{path_type}]({len(path) // 2}跳)[{i + 1}/{len(paths)}]: "
            print_color(path_info_str, COLOR_HIGHLIGHT, end='')

            for j, node_or_dist in enumerate(path):
                if isinstance(node_or_dist, (int, float)):
                    print_color(f" <{node_or_dist / 1000:.3f}km>", end='')
                else:
                    if j == 0:
                        print_color(f"[{node_or_dist}]", end='')
                    else:
                        print_color(f"->[{node_or_dist}]", end='')
            print()
        print_color('---------------------------------')

    def _display_paths_with_hops_and_dist(self, paths: list, path_type: str):
        """格式化并显示突出跳数和多样性的路径"""
        if not paths:
            return

        print_color('---------------------------------')
        print_color(f"以下是所有 {path_type} 路由:")
        
        # 跳数已经是最短，所以我们按路径名排序以确保展示一致性
        # 这里无需额外排序，因为 NetworkX 的 all_shortest_paths 已经保证了跳数最短
        # 我们可以对路径进行简单的字母排序，以保持多次运行的展示顺序一致
        paths_sorted_by_name = sorted(paths, key=lambda p: [str(item) for item in p])

        for i, path in enumerate(paths_sorted_by_name):
            total_distance = path[-1]
            path_info_str = f"[{path_type}]({len(path) // 2}跳)[{i + 1}/{len(paths_sorted_by_name)}] <总距离:{total_distance / 1000:.3f}km>: "
            print_color(path_info_str, COLOR_HIGHLIGHT, end='')

            for j, node_or_dist in enumerate(path):
                if isinstance(node_or_dist, (int, float)):
                    print_color(f" <{node_or_dist / 1000:.3f}km>", end='')
                else:
                    if j == 0:
                        print_color(f"[{node_or_dist}]", end='')
                    else:
                        print_color(f"->[{node_or_dist}]", end='')
            print()
        print_color('---------------------------------')


    def push_new_graph(self, remove_list: list, action_type: str):
        """根据变更生成并保存新版本的图"""
        current_graph = self.get_current_graph()
        if not current_graph:
            return

        new_graph = current_graph.copy()
        if action_type == 'node':
            new_graph.remove_nodes_from(remove_list)
        elif action_type == 'edge':
            edge_list = [(remove_list[i], remove_list[i + 1]) for i in range(0, len(remove_list), 2)]
            new_graph.remove_edges_from(edge_list)
        
        self.graphs.append(new_graph)
        self.finger += 1
        print_color(f"已创建新版本的拓扑图 (版本: {self.finger})", COLOR_INFO)

    def pop_last_graph(self):
        """回退到上一个版本的图"""
        if self.finger > 0:
            self.graphs.pop()
            self.finger -= 1
            print_color(f"已回退到上一个版本 (版本: {self.finger})", COLOR_INFO)
        else:
            print_color("已是初始版本，无法回退。", COLOR_WARNING)

    def get_valid_nodes(self, node_list: list) -> bool:
        """检查节点列表是否都在当前图中"""
        current_graph = self.get_current_graph()
        if not current_graph:
            return False
        
        invalid_nodes = [node for node in node_list if node not in current_graph]
        if invalid_nodes:
            print_color(f"以下节点不在图中，请重新输入: {', '.join(invalid_nodes)}", COLOR_WARNING)
            return False
        return True


# ---
# 用户交互与主程序流程类
# ---

class TrunkRouteApp:
    """管理整个应用程序的生命周期和用户交互"""

    def __init__(self):
        self.topology = NetworkTopology(db_config={'table_name': 'all_trunk_201803'})
        self.last_start_node = None
        self.last_end_node = None
    
    def _prompt_user_choices(self) -> dict:
        """询问用户数据库查询条件，替代 dbselectchoose"""
        choices = {
            'fiber': '24',
            'rate': '0.85',
            'withoutid': ['K135', 'K133'],
            'yesorno': 'Y'
        }
        
        cable_type = input('请选择资源类型：已使用(u/U) 或 新建(n/N，默认)： ').strip().lower()
        choices['uandn'] = cable_type if cable_type in ['u', 'U'] else 'n'
        
        if choices['uandn'] == 'n':
            fiber_input = input('请选择光缆芯数（示例：72；默认24，0为全部）： ').strip()
            if fiber_input and fiber_input != '0':
                choices['fiber'] = fiber_input
            
            rate_input = input('请选择光缆占用率（示例：0.7；默认0.85，0为全部）： ').strip()
            if rate_input and rate_input != '0':
                choices['rate'] = rate_input
        
        return choices

    def _prompt_nodes(self, prompt: str) -> list:
        """提示用户输入节点或边并进行校验"""
        while True:
            user_input = input(prompt).strip()
            if not user_input:
                continue
            nodes = user_input.split()
            if self.topology.get_valid_nodes(nodes):
                return nodes
    
    def _recalculate_route(self):
        """如果存在上次查询的节点，则在新图上重新计算并显示路径"""
        if self.last_start_node and self.last_end_node:
            print_color("\n检测到拓扑图已更新，正在重新计算上次的路由...", COLOR_INFO)
            self.topology.find_routes_between_nodes(self.last_start_node, self.last_end_node)

    def _main_loop(self):
        """程序主循环，处理用户命令"""
        while True:
            command = input('\n输入命令 (route, delnode, deledge, back, exit): ').strip().lower()
            
            if command == 'route':
                nodes_to_route = self._prompt_nodes('输入路由节点列表，以空格分隔： ')
                if len(nodes_to_route) == 2:
                    self.last_start_node = nodes_to_route[0]
                    self.last_end_node = nodes_to_route[1]
                    self.topology.find_routes_between_nodes(self.last_start_node, self.last_end_node)
                elif len(nodes_to_route) > 2:
                    print_color("当前仅支持查询两个节点间的路由。")
            
            elif command == 'delnode':
                nodes_to_remove = self._prompt_nodes('输入要删除的节点，以空格分隔： ')
                self.topology.push_new_graph(nodes_to_remove, 'node')
                self._recalculate_route()
            
            elif command == 'deledge':
                edges_to_remove = self._prompt_nodes('输入要删除的边（节点对），以空格分隔： ')
                self.topology.push_new_graph(edges_to_remove, 'edge')
                self._recalculate_route()
            
            elif command == 'back':
                self.topology.pop_last_graph()
                self._recalculate_route()
            
            elif command == 'exit':
                print_color('感谢使用，再见！', COLOR_INFO)
                break
            
            else:
                print_color('命令无效，请重新输入。', COLOR_WARNING)

    def run(self):
        """程序的入口点"""
        print_color(f"系统信息: {platform.uname()}", COLOR_INFO)
        user_choices = self._prompt_user_choices()
        self.topology.load_initial_topology(user_choices)
        self._main_loop()

# ---
# 程序启动
# ---

def startup():
    """主启动函数，与 cmd 框架集成"""
    app = TrunkRouteApp()
    app.run()

if __name__ == '__main__':
    startup()