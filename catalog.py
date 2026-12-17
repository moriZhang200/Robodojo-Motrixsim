"""Playable task catalog. Keys are the upstream ARX X5 layout names."""

from pathlib import Path
import json
from functools import lru_cache

ASSETS = Path(__file__).resolve().parent / "assets"
# Keep the initial three keyboard shortcuts in the same order.
INDEX = {
    "stack_blocks": ("自由叠块", "把三个方块叠成一摞，顺序不限，最后双臂归位。"),
    "stack_blocks_by_language": ("按顺序叠块", ""),
    "push_T": ("推 T 对齐", "把红色 T 推到灰色轮廓上，不可抬起，最后双臂归位。"),
    "align_blocks": ("方块排齐", "用三角尺把三块推成整齐的一行，不能抬起方块，最后归位。"),
    "arrange_largest_number": ("排列最大数", "将数字从大到小放到垫子上，排出最大的整数。"),
    "build_tower": ("搭塔", "用木块支撑两层木板，搭好塔后双臂归位。"),
    "classify_objects": ("物品分类", "把相同类别的物品放进同一个篮子，每篮一类。"),
    "classify_objects_by_language": ("指定分类", ""),
    "cover_blocks": ("记忆翻杯", "从左到右盖住方块，记住颜色，再按红、绿、蓝依次揭杯。"),
    "deposit_coin": ("投硬币", "从支架拿起硬币，插进存钱罐的投币口。"),
    "fasten_screws": ("拧紧螺母", "把螺母套到同色螺栓上，拧紧后松开双爪。"),
    "fill_egg_holder": ("收鸡蛋", "把篮子里的四个鸡蛋放进蛋盒，最后合上盖子。"),
    "fill_pen_holder": ("收笔", "一手扶笔筒，另一手放入所有笔，再放下笔筒。"),
    "fold_clothes": ("叠衣服", "把两侧袖口向中间折，再把下摆折到肩部，整理平齐。"),
    "general_pickup": ("指定抓取", ""),
    "hang_mugs": ("挂杯子", "把三个杯子分别挂到杯架上，注意杯把的方向。"),
    "imitate_sorting_sequence": ("模仿分拣", "先看对侧机械臂示范，再按同样的物品顺序放进自己的篮子。"),
    "insert_key": ("插钥匙", "拿起钥匙，换手后插入锁孔，再转动钥匙。"),
    "insert_tubes": ("放试管", "把三支试管插入试管架。"),
    "make_kong": ("麻将开杠", "等对手出牌，再用对应的三张牌开杠。"),
    "make_toast": ("烤面包", "从架子上取两片面包，分别放入烤面包机两槽，再压下手柄。"),
    "match_and_pick_from_conveyor": (
        "传送带配对",
        "记住传送带上第一个物品，再次出现时提起它超过 10 cm。",
    ),
    "organize_table": ("整理桌面", "闹钟放抽屉柜上，摆件放底座，鼠标放鼠标垫，键盘推入框内。"),
    "pack_objects_into_box": ("物品装箱", "将所有物品正面朝左放进盒子。"),
    "pick_from_conveyor_by_image": (
        "看图分拣",
        "提起篮子超过 8 cm，按照片抓取传送带上的目标，放进篮子。",
    ),
    "play_Xylophone": ("敲木琴", "取下琴槌，从左到右依次敲击所有琴键，每次敲后抬槌。"),
    "play_stacking_toy": ("套叠玩具", "按形状把所有玩具套到对应的柱子上。"),
    "play_tic_tac_toe": ("井字棋", "先手放一枚棋子后归位等对手，轮流落子，直到填满九格。"),
    "plug_in_charger": ("插充电器", "对准插孔，把充电器插入插座。"),
    "pour_balls_into_vase": ("倒小球", "把杯子中的小球倒进花瓶。"),
    "pour_by_language": ("按指令倒酒", ""),
    "pour_liquid_into_cup": ("倒水入杯", "拿起瓶子，把液体倒进杯子，再将瓶子扶正。"),
    "press_by_number": ("按数字按键", "从左到右，按数字牌次数按红键，每组结束按蓝键确认。"),
    "put_bottles_into_dustbin": ("瓶子入桶", "把四个瓶子放到垃圾桶中。"),
    "solve_equation": ("补全算式", "选择正确的数字或运算符放到空位，使等式成立。"),
    "sort_nesting_dolls_by_size": ("套娃排序", "从左到右按从小到大给五个套娃排序。"),
    "stack_bowls": ("叠碗", "将三只碗正向套叠在一起，最后双臂归位。"),
    "store_laptop_and_headphones": ("收电脑耳机", "先挂好耳机，把笔记本电脑合上，再竖放进收纳架。"),
    "store_tools_in_toolbox": ("收工具", "将四件工具放进工具箱对应的位置，调整好朝向。"),
    "swap_T": ("交换 T 块", "交换两个 T 形件的位置和朝向。"),
    "swap_blocks": ("交换方块", "用空垫交换两个方块，每移动一次就按一次按钮。"),
    "sweep_blocks": ("扫方块", "捡起扫帚交给右臂，配合簸箕把物品扫入。"),
}
RANDOM = sorted(f.stem[:-2] for f in (ASSETS / "layouts").glob("*_random_0.json"))
TASKS = tuple(INDEX) + tuple(RANDOM)
NAMES = [INDEX[k.removesuffix("_random")][0] + (" · 随机" if k in RANDOM else "") for k in TASKS]
DUELS = ("play_tic_tac_toe", "make_kong", "imitate_sorting_sequence")
LABELS = {
    "violet": "紫",
    "turquoise": "蓝绿",
    "blue": "蓝",
    "green": "绿",
    "red": "红",
    "yellow": "黄",
    "orange": "橙",
    "cyan": "青",
    "purple": "紫",
    "brown": "棕",
    "white": "白",
    "black": "黑",
    "pink": "粉",
    "shovel": "淡紫色塑料铲",
    "chocolate_bar": "巧克力",
    "car": "小车",
    "wooden_toy": "木玩具",
    "watch": "手表",
    "pen": "笔",
    "garage": "车库模型",
    "toy_car": "玩具车",
    "scissor": "薄荷绿剪刀",
    "seashell": "海螺壳",
    "hammer": "锤子",
    "phone": "手机",
    "toy": "玩具",
    "action_camera": "运动相机",
    "earbuds": "耳机",
    "game_machine": "游戏机",
    "puppet": "玩偶",
    "cutter": "裁纸刀",
}


def text_for(task, instruction, records):
    import re

    key = task.removesuffix("_random")
    if task == "push_T_random":
        return INDEX[key][1].replace("红色", "蓝色")
    if key == "stack_blocks_by_language":
        order = [
            LABELS.get(c, c)
            for c in re.findall(r"\b(?:red|blue|green|orange|yellow|cyan)\b", instruction)
        ]
        return "从下到上按 " + " → ".join(order) + " 的顺序叠好，最后双臂归位。"
    if key == "classify_objects_by_language":
        return (
            "从左到右三个篮子依次放"
            + "、".join(
                LABELS.get(x, x) for x in re.findall(r"(?:Put |, (?:and )?)(.*?) objects", instruction)
            )
            + "，最后双臂归位。"
        )
    if key == "pour_by_language":
        colors = re.findall(r"(\w+) (?:bottle|bowl)", instruction)
        colors = [LABELS.get(x, x) for x in colors]
        return (
            "依次倒入  "
            + "，".join(a + "瓶 → " + b + "碗" for a, b in zip(colors[::2], colors[1::2]))
            + "，再归位。"
        )
    if key == "general_pickup":
        cat = next(o["category"] for o in records if o["label"] == "target")
        return "在杂物中找到" + LABELS.get(cat, cat.replace("_", " ")) + "，将它提起超过 10 cm。"
    return INDEX[key][1]


@lru_cache(768)
def read(path):
    return json.loads(path.read_text())


def records(layout):
    result = []
    for kind in ("Rigid", "Articulation", "Geometry", "Dynamic", "Garment", "Fluid"):
        for cat, items in layout.get(kind, {}).items():
            if cat == "camera_stand":
                continue
            for obj in items:
                idx = obj["category_idx"]
                source = "Clutter" if obj.get("type") == "cluttered" else kind
                folder = ASSETS / "objects" / source / cat / f"{idx:05d}"
                label = obj.get("label") or "clutter_" + str(len(result))
                data = read(folder / "metadata.json")
                model = read(folder / "model.json")
                result.append(
                    dict(
                        obj,
                        kind=kind,
                        category=cat,
                        label=label,
                        inst_name=label,
                        folder=folder,
                        model=model,
                        metadata=dict(data, model_id=idx, model_name=cat),
                    )
                )
    return result
