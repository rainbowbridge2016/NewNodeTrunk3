# -*- coding: utf-8 -*-
__author__ = 'Rainbow'

import psycopg2
from colorama import init, Fore, Style
import sys

# 初始化 colorama
init(autoreset=True)

# 定义颜色常量，与 trunkroute.py 保持一致
COLOR_INFO = Fore.CYAN + Style.BRIGHT
COLOR_WARNING = Fore.RED + Style.BRIGHT
COLOR_SUCCESS = Fore.GREEN + Style.BRIGHT

def print_color(text: str, color: str = COLOR_INFO, end: str = '\n'):
    """一个简单的彩色打印函数"""
    sys.stdout.write(color + text + Style.RESET_ALL + end)
    sys.stdout.flush()

def get_data_from_db(
    sentence: str,
    dbname: str = "nodetrunk201803",
    username: str = "postgres",
    passwd: str = "000000",
    hostip: str = "127.0.0.1",
    portnum: str = "5433"
) -> list:
    """
    连接数据库并执行SQL查询。
    
    参数:
    - sentence: 要执行的SQL查询语句。
    - dbname: 数据库名称。
    - username: 用户名。
    - passwd: 密码。
    - hostip: 主机IP。
    - portnum: 端口号。
    
    返回:
    - 查询结果的列表。如果发生错误，返回空列表。
    """
    conn = None
    try:
        print_color('正在连接数据库...', COLOR_INFO, end='')
        conn = psycopg2.connect(
            database=dbname,
            user=username,
            password=passwd,
            host=hostip,
            port=portnum
        )
        print_color('连接成功！', COLOR_SUCCESS)
        
        with conn.cursor() as cur:
            print_color('正在执行查询...', COLOR_INFO, end='')
            cur.execute(sentence)
            rows = cur.fetchall()
            print_color('查询完成。', COLOR_SUCCESS)
        
        return rows
        
    except psycopg2.Error as e:
        print_color(f"数据库连接或查询错误：{e}", COLOR_WARNING)
        return []
        
    finally:
        if conn:
            conn.close()
            print_color('数据库连接已关闭。', COLOR_INFO)

# 示例：如何使用这个函数
if __name__ == '__main__':
    # 这里的连接信息仅作演示，在实际应用中应从配置文件读取
    sample_sql = "SELECT 'hello' as message;"
    results = get_data_from_db(sample_sql, passwd="your_password")
    
    if results:
        print(results)