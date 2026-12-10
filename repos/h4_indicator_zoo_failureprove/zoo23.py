# -*- coding: utf-8 -*-
"""
第二十三轮：把前三批指标规则原样用到 4 小时 K 线上。
rules(O, C, H, L, V) 依次给出第三轮的 21 类（去掉日历类）、第二十一轮的 40 种、第二十二轮的 14 种 TradingView 社区脚本的规则，
参数不变，按 K 线根数算（规则名里的“天”“日”在这一轮都指 4 小时的 K 线）。类别名前面加上出处，免得重名。
三个规则文件和前三轮登记时的完全相同（SHA-256 见登记哈希.txt）。
"""
import zoo21
import zoo22
import zoo3


def rules(O, C, H, L, V):
    for fam, name, pos in zoo3.rules(C, H, L, V):
        if fam == "日历":
            continue
        yield "第三轮 · " + fam, name, pos
    for fam, name, pos in zoo21.rules(O, C, H, L, V):
        yield "第二十一轮 · " + fam, name, pos
    for fam, name, pos in zoo22.rules(O, C, H, L, V):
        yield "第二十二轮 · " + fam, name, pos
