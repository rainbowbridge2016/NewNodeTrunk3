# -*- coding: utf-8 -*-
__author__ = 'Rainbow'

import cmd
import sys
# 集中导入所有模块，方便管理和提高效率
import trunkroute
'''
import listnode
import nodeforword
import nodeforwordlist
import trunkroute
import nodeforodf
import servicesearch
import odfsearch
import cabledetial
# 假设 scprint 是一个自定义模块
# from scprint import print as scprint_print
'''


class NodeTrunkCLI(cmd.Cmd):
    """通信网络拓扑调度命令行工具"""
    
    def __init__(self):
        cmd.Cmd.__init__(self)
        self.prompt = "Node&Trunk_3 Info:>> "

    def do_listnode(self, line):
        """列出所有节点信息"""
        listnode.nodelist()

    def do_nodefor(self, line):
        """执行节点转发操作"""
        nodeforword.nodefor()

    def do_nodeforlist(self, line):
        """列出节点转发列表"""
        nodeforwordlist.nodeforlist()

    def do_route(self, line):
        """查询物理光路路由"""
        trunkroute.startup()

    def do_nodeodf(self, line):
        """查询节点ODF信息"""
        nodeforodf.nodeodf()

    def do_yewu(self, line):
        """查询特定业务信息"""
        servicesearch.searchsev()

    def do_odf(self, line):
        """查询ODF信息"""
        odfsearch.searchodf()

    def do_odfdl(self, line):
        """查询ODF详细信息"""
        odfsearch.searchodfdetial()

    def do_trunkd(self, line):
        """查询物理光路详细信息"""
        cabledetial.TrunkCableInfo()

    def do_quit(self, line):
        """退出程序"""
        print('..................---===Thanks, Bye. ===---..................')
        # 如果你之前使用 scprint，可以像下面这样调用
        # scprint_print('..................---===Thanks, Bye. ===---..................', color='DarkSeaGreen4', bcolor='Grey7')
        return True

    # 给 do_quit 添加别名，这样用户输入 nt 也能退出
    def do_nt(self, line):
        """退出程序（do_quit的别名）"""
        return self.do_quit(line)


if __name__ == '__main__':
    # 将入口类的名字从 nodetrunkinfo 修改为更具描述性的 NodeTrunkCLI
    NodeTrunkCLI().cmdloop()