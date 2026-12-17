# ARX X5 本地题库

按窗口题库中的顺序排列，共 42 道基础题和 12 个随机变体。按 [快速开始](README.md#快速开始) 运行程序后，用方向键选题，按 `A / D` 翻页，按 `[ / ]` 切换布局。点击表中的布局编号可查看对应的头部相机预览。

题面提示以布局 1 为例。颜色、物品、数字和顺序可能随布局改变，以窗口里的题面及场景为准。“分步”表示未通过时仍可能按原版进度给分。步数上限仅在 `--timed` 模式生效。默认不限步数。

命令行示例为 `.venv/bin/python play.py --task insert_tubes --layout 0`。命令行的布局编号从 0 开始。更多操作见 [使用说明](README.md)。

## [第 1 页](docs/images/menu1.png)

| 编号 | 题目与原版规则 | 布局预览 | 得分 | 步数上限 | 题面提示 |
| --- | --- | --- | --- | --- | --- |
| 01 | 自由叠块<br>[`stack_blocks`](dojo_rules/tasks/stack_blocks.py) | [1](assets/previews/stack_blocks_0.png) · [2](assets/previews/stack_blocks_1.png) · [3](assets/previews/stack_blocks_2.png) | 分步 | 550 | 把三个方块叠成一摞，顺序不限，最后双臂归位。 |
| 02 | 按顺序叠块<br>[`stack_blocks_by_language`](dojo_rules/tasks/stack_blocks_by_language.py) | [1](assets/previews/stack_blocks_by_language_0.png) · [2](assets/previews/stack_blocks_by_language_1.png) · [3](assets/previews/stack_blocks_by_language_2.png) | 分步 | 400 | 从下到上按 蓝 → 黄 → 橙 的顺序叠好，最后双臂归位。 |
| 03 | 推 T 对齐<br>[`push_T`](dojo_rules/tasks/push_T.py) | [1](assets/previews/push_T_0.png) · [2](assets/previews/push_T_1.png) · [3](assets/previews/push_T_2.png) | 通过制 | 600 | 把红色 T 推到灰色轮廓上，不可抬起，最后双臂归位。 |
| 04 | 方块排齐<br>[`align_blocks`](dojo_rules/tasks/align_blocks.py) | [1](assets/previews/align_blocks_0.png) · [2](assets/previews/align_blocks_1.png) · [3](assets/previews/align_blocks_2.png) | 通过制 | 200 | 用三角尺把三块推成整齐的一行，不能抬起方块，最后归位。 |
| 05 | 排列最大数<br>[`arrange_largest_number`](dojo_rules/tasks/arrange_largest_number.py) | [1](assets/previews/arrange_largest_number_0.png) · [2](assets/previews/arrange_largest_number_1.png) · [3](assets/previews/arrange_largest_number_2.png) | 分步 | 1050 | 将数字从大到小放到垫子上，排出最大的整数。 |
| 06 | 搭塔<br>[`build_tower`](dojo_rules/tasks/build_tower.py) | [1](assets/previews/build_tower_0.png) · [2](assets/previews/build_tower_1.png) · [3](assets/previews/build_tower_2.png) | 分步 | 1050 | 用木块支撑两层木板，搭好塔后双臂归位。 |
| 07 | 物品分类<br>[`classify_objects`](dojo_rules/tasks/classify_objects.py) | [1](assets/previews/classify_objects_0.png) · [2](assets/previews/classify_objects_1.png) · [3](assets/previews/classify_objects_2.png) | 分步 | 1100 | 把相同类别的物品放进同一个篮子，每篮一类。 |
| 08 | 指定分类<br>[`classify_objects_by_language`](dojo_rules/tasks/classify_objects_by_language.py) | [1](assets/previews/classify_objects_by_language_0.png) · [2](assets/previews/classify_objects_by_language_1.png) · [3](assets/previews/classify_objects_by_language_2.png) | 分步 | 1100 | 从左到右三个篮子依次放小车、手表、木玩具，最后双臂归位。 |
| 09 | 记忆翻杯<br>[`cover_blocks`](dojo_rules/tasks/cover_blocks.py) | [1](assets/previews/cover_blocks_0.png) · [2](assets/previews/cover_blocks_1.png) · [3](assets/previews/cover_blocks_2.png) | 分步 | 800 | 从左到右盖住方块，记住颜色，再按红、绿、蓝依次揭杯。 |

## [第 2 页](docs/images/menu2.png)

| 编号 | 题目与原版规则 | 布局预览 | 得分 | 步数上限 | 题面提示 |
| --- | --- | --- | --- | --- | --- |
| 10 | 投硬币<br>[`deposit_coin`](dojo_rules/tasks/deposit_coin.py) | [1](assets/previews/deposit_coin_0.png) · [2](assets/previews/deposit_coin_1.png) · [3](assets/previews/deposit_coin_2.png) | 分步 | 300 | 从支架拿起硬币，插进存钱罐的投币口。 |
| 11 | 拧紧螺母<br>[`fasten_screws`](dojo_rules/tasks/fasten_screws.py) | [1](assets/previews/fasten_screws_0.png) · [2](assets/previews/fasten_screws_1.png) · [3](assets/previews/fasten_screws_2.png) | 分步 | 1900 | 把螺母套到同色螺栓上，拧紧后松开双爪。 |
| 12 | 收鸡蛋<br>[`fill_egg_holder`](dojo_rules/tasks/fill_egg_holder.py) | [1](assets/previews/fill_egg_holder_0.png) · [2](assets/previews/fill_egg_holder_1.png) · [3](assets/previews/fill_egg_holder_2.png) | 分步 | 700 | 把篮子里的四个鸡蛋放进蛋盒，最后合上盖子。 |
| 13 | 收笔<br>[`fill_pen_holder`](dojo_rules/tasks/fill_pen_holder.py) | [1](assets/previews/fill_pen_holder_0.png) · [2](assets/previews/fill_pen_holder_1.png) · [3](assets/previews/fill_pen_holder_2.png) | 分步 | 1100 | 一手扶笔筒，另一手放入所有笔，再放下笔筒。 |
| 14 | 叠衣服<br>[`fold_clothes`](dojo_rules/tasks/fold_clothes.py) | [1](assets/previews/fold_clothes_0.png) · [2](assets/previews/fold_clothes_1.png) · [3](assets/previews/fold_clothes_2.png) | 分步 | 500 | 把两侧袖口向中间折，再把下摆折到肩部，整理平齐。 |
| 15 | 指定抓取<br>[`general_pickup`](dojo_rules/tasks/general_pickup.py) | [1](assets/previews/general_pickup_0.png) · [2](assets/previews/general_pickup_1.png) · [3](assets/previews/general_pickup_2.png) | 通过制 | 200 | 在杂物中找到薄荷绿剪刀，将它提起超过 10 cm。 |
| 16 | 挂杯子<br>[`hang_mugs`](dojo_rules/tasks/hang_mugs.py) | [1](assets/previews/hang_mugs_0.png) · [2](assets/previews/hang_mugs_1.png) · [3](assets/previews/hang_mugs_2.png) | 分步 | 800 | 把三个杯子分别挂到杯架上，注意杯把的方向。 |
| 17 | 模仿分拣<br>[`imitate_sorting_sequence`](dojo_rules/tasks/imitate_sorting_sequence.py) | [1](assets/previews/imitate_sorting_sequence_0.png) · [2](assets/previews/imitate_sorting_sequence_1.png) · [3](assets/previews/imitate_sorting_sequence_2.png) | 分步 | 1600 | 先看对侧机械臂示范，再按同样的物品顺序放进自己的篮子。 |
| 18 | 插钥匙<br>[`insert_key`](dojo_rules/tasks/insert_key.py) | [1](assets/previews/insert_key_0.png) · [2](assets/previews/insert_key_1.png) · [3](assets/previews/insert_key_2.png) | 分步 | 300 | 拿起钥匙，换手后插入锁孔，再转动钥匙。 |

## [第 3 页](docs/images/menu3.png)

| 编号 | 题目与原版规则 | 布局预览 | 得分 | 步数上限 | 题面提示 |
| --- | --- | --- | --- | --- | --- |
| 19 | 放试管<br>[`insert_tubes`](dojo_rules/tasks/insert_tubes.py) | [1](assets/previews/insert_tubes_0.png) · [2](assets/previews/insert_tubes_1.png) · [3](assets/previews/insert_tubes_2.png) | 分步 | 500 | 把三支试管插入试管架。 |
| 20 | 麻将开杠<br>[`make_kong`](dojo_rules/tasks/make_kong.py) | [1](assets/previews/make_kong_0.png) · [2](assets/previews/make_kong_1.png) · [3](assets/previews/make_kong_2.png) | 通过制 | 600 | 等对手出牌，再用对应的三张牌开杠。 |
| 21 | 烤面包<br>[`make_toast`](dojo_rules/tasks/make_toast.py) | [1](assets/previews/make_toast_0.png) · [2](assets/previews/make_toast_1.png) · [3](assets/previews/make_toast_2.png) | 分步 | 1400 | 从架子上取两片面包，分别放入烤面包机两槽，再压下手柄。 |
| 22 | 传送带配对<br>[`match_and_pick_from_conveyor`](dojo_rules/tasks/match_and_pick_from_conveyor.py) | [1](assets/previews/match_and_pick_from_conveyor_0.png) · [2](assets/previews/match_and_pick_from_conveyor_1.png) · [3](assets/previews/match_and_pick_from_conveyor_2.png) | 通过制 | 700 | 记住传送带上第一个物品，再次出现时提起它超过 10 cm。 |
| 23 | 整理桌面<br>[`organize_table`](dojo_rules/tasks/organize_table.py) | [1](assets/previews/organize_table_0.png) · [2](assets/previews/organize_table_1.png) · [3](assets/previews/organize_table_2.png) | 分步 | 1000 | 闹钟放抽屉柜上，摆件放底座，鼠标放鼠标垫，键盘推入框内。 |
| 24 | 物品装箱<br>[`pack_objects_into_box`](dojo_rules/tasks/pack_objects_into_box.py) | [1](assets/previews/pack_objects_into_box_0.png) · [2](assets/previews/pack_objects_into_box_1.png) · [3](assets/previews/pack_objects_into_box_2.png) | 分步 | 1300 | 将所有物品正面朝左放进盒子。 |
| 25 | 看图分拣<br>[`pick_from_conveyor_by_image`](dojo_rules/tasks/pick_from_conveyor_by_image.py) | [1](assets/previews/pick_from_conveyor_by_image_0.png) · [2](assets/previews/pick_from_conveyor_by_image_1.png) · [3](assets/previews/pick_from_conveyor_by_image_2.png) | 通过制 | 700 | 提起篮子超过 8 cm，按照片抓取传送带上的目标，放进篮子。 |
| 26 | 敲木琴<br>[`play_Xylophone`](dojo_rules/tasks/play_Xylophone.py) | [1](assets/previews/play_Xylophone_0.png) · [2](assets/previews/play_Xylophone_1.png) · [3](assets/previews/play_Xylophone_2.png) | 通过制 | 500 | 取下琴槌，从左到右依次敲击所有琴键，每次敲后抬槌。 |
| 27 | 套叠玩具<br>[`play_stacking_toy`](dojo_rules/tasks/play_stacking_toy.py) | [1](assets/previews/play_stacking_toy_0.png) · [2](assets/previews/play_stacking_toy_1.png) · [3](assets/previews/play_stacking_toy_2.png) | 分步 | 1200 | 按形状把所有玩具套到对应的柱子上。 |

## [第 4 页](docs/images/menu4.png)

| 编号 | 题目与原版规则 | 布局预览 | 得分 | 步数上限 | 题面提示 |
| --- | --- | --- | --- | --- | --- |
| 28 | 井字棋<br>[`play_tic_tac_toe`](dojo_rules/tasks/play_tic_tac_toe.py) | [1](assets/previews/play_tic_tac_toe_0.png) · [2](assets/previews/play_tic_tac_toe_1.png) · [3](assets/previews/play_tic_tac_toe_2.png) | 分步 | 1100 | 先手放一枚棋子后归位等对手，轮流落子，直到填满九格。 |
| 29 | 插充电器<br>[`plug_in_charger`](dojo_rules/tasks/plug_in_charger.py) | [1](assets/previews/plug_in_charger_0.png) · [2](assets/previews/plug_in_charger_1.png) · [3](assets/previews/plug_in_charger_2.png) | 通过制 | 400 | 对准插孔，把充电器插入插座。 |
| 30 | 倒小球<br>[`pour_balls_into_vase`](dojo_rules/tasks/pour_balls_into_vase.py) | [1](assets/previews/pour_balls_into_vase_0.png) · [2](assets/previews/pour_balls_into_vase_1.png) · [3](assets/previews/pour_balls_into_vase_2.png) | 通过制 | 600 | 把杯子中的小球倒进花瓶。 |
| 31 | 按指令倒酒<br>[`pour_by_language`](dojo_rules/tasks/pour_by_language.py) | [1](assets/previews/pour_by_language_0.png) · [2](assets/previews/pour_by_language_1.png) · [3](assets/previews/pour_by_language_2.png) | 分步 | 800 | 依次倒入  紫瓶 → 黑碗，红瓶 → 白碗，蓝绿瓶 → 棕碗，再归位。 |
| 32 | 倒水入杯<br>[`pour_liquid_into_cup`](dojo_rules/tasks/pour_liquid_into_cup.py) | [1](assets/previews/pour_liquid_into_cup_0.png) · [2](assets/previews/pour_liquid_into_cup_1.png) · [3](assets/previews/pour_liquid_into_cup_2.png) | 通过制 | 400 | 拿起瓶子，把液体倒进杯子，再将瓶子扶正。 |
| 33 | 按数字按键<br>[`press_by_number`](dojo_rules/tasks/press_by_number.py) | [1](assets/previews/press_by_number_0.png) · [2](assets/previews/press_by_number_1.png) · [3](assets/previews/press_by_number_2.png) | 通过制 | 700 | 从左到右，按数字牌次数按红键，每组结束按蓝键确认。 |
| 34 | 瓶子入桶<br>[`put_bottles_into_dustbin`](dojo_rules/tasks/put_bottles_into_dustbin.py) | [1](assets/previews/put_bottles_into_dustbin_0.png) · [2](assets/previews/put_bottles_into_dustbin_1.png) · [3](assets/previews/put_bottles_into_dustbin_2.png) | 分步 | 700 | 把四个瓶子放到垃圾桶中。 |
| 35 | 补全算式<br>[`solve_equation`](dojo_rules/tasks/solve_equation.py) | [1](assets/previews/solve_equation_0.png) · [2](assets/previews/solve_equation_1.png) · [3](assets/previews/solve_equation_2.png) | 通过制 | 300 | 选择正确的数字或运算符放到空位，使等式成立。 |
| 36 | 套娃排序<br>[`sort_nesting_dolls_by_size`](dojo_rules/tasks/sort_nesting_dolls_by_size.py) | [1](assets/previews/sort_nesting_dolls_by_size_0.png) · [2](assets/previews/sort_nesting_dolls_by_size_1.png) · [3](assets/previews/sort_nesting_dolls_by_size_2.png) | 通过制 | 1050 | 从左到右按从小到大给五个套娃排序。 |

## [第 5 页](docs/images/menu5.png)

| 编号 | 题目与原版规则 | 布局预览 | 得分 | 步数上限 | 题面提示 |
| --- | --- | --- | --- | --- | --- |
| 37 | 叠碗<br>[`stack_bowls`](dojo_rules/tasks/stack_bowls.py) | [1](assets/previews/stack_bowls_0.png) · [2](assets/previews/stack_bowls_1.png) · [3](assets/previews/stack_bowls_2.png) | 分步 | 800 | 将三只碗正向套叠在一起，最后双臂归位。 |
| 38 | 收电脑耳机<br>[`store_laptop_and_headphones`](dojo_rules/tasks/store_laptop_and_headphones.py) | [1](assets/previews/store_laptop_and_headphones_0.png) · [2](assets/previews/store_laptop_and_headphones_1.png) · [3](assets/previews/store_laptop_and_headphones_2.png) | 分步 | 800 | 先挂好耳机，把笔记本电脑合上，再竖放进收纳架。 |
| 39 | 收工具<br>[`store_tools_in_toolbox`](dojo_rules/tasks/store_tools_in_toolbox.py) | [1](assets/previews/store_tools_in_toolbox_0.png) · [2](assets/previews/store_tools_in_toolbox_1.png) · [3](assets/previews/store_tools_in_toolbox_2.png) | 分步 | 900 | 将四件工具放进工具箱对应的位置，调整好朝向。 |
| 40 | 交换 T 块<br>[`swap_T`](dojo_rules/tasks/swap_T.py) | [1](assets/previews/swap_T_0.png) · [2](assets/previews/swap_T_1.png) · [3](assets/previews/swap_T_2.png) | 通过制 | 400 | 交换两个 T 形件的位置和朝向。 |
| 41 | 交换方块<br>[`swap_blocks`](dojo_rules/tasks/swap_blocks.py) | [1](assets/previews/swap_blocks_0.png) · [2](assets/previews/swap_blocks_1.png) · [3](assets/previews/swap_blocks_2.png) | 通过制 | 700 | 用空垫交换两个方块，每移动一次就按一次按钮。 |
| 42 | 扫方块<br>[`sweep_blocks`](dojo_rules/tasks/sweep_blocks.py) | [1](assets/previews/sweep_blocks_0.png) · [2](assets/previews/sweep_blocks_1.png) · [3](assets/previews/sweep_blocks_2.png) | 通过制 | 1000 | 捡起扫帚交给右臂，配合簸箕把物品扫入。 |
| 43 | 排列最大数 · 随机<br>[`arrange_largest_number_random`](dojo_rules/tasks/arrange_largest_number_random.py) | [1](assets/previews/arrange_largest_number_random_0.png) · [2](assets/previews/arrange_largest_number_random_1.png) · [3](assets/previews/arrange_largest_number_random_2.png) | 分步 | 1050 | 将数字从大到小放到垫子上，排出最大的整数。 |
| 44 | 叠衣服 · 随机<br>[`fold_clothes_random`](dojo_rules/tasks/fold_clothes_random.py) | [1](assets/previews/fold_clothes_random_0.png) · [2](assets/previews/fold_clothes_random_1.png) · [3](assets/previews/fold_clothes_random_2.png) | 分步 | 500 | 把两侧袖口向中间折，再把下摆折到肩部，整理平齐。 |
| 45 | 挂杯子 · 随机<br>[`hang_mugs_random`](dojo_rules/tasks/hang_mugs_random.py) | [1](assets/previews/hang_mugs_random_0.png) · [2](assets/previews/hang_mugs_random_1.png) · [3](assets/previews/hang_mugs_random_2.png) | 分步 | 800 | 把三个杯子分别挂到杯架上，注意杯把的方向。 |

## [第 6 页](docs/images/menu6.png)

| 编号 | 题目与原版规则 | 布局预览 | 得分 | 步数上限 | 题面提示 |
| --- | --- | --- | --- | --- | --- |
| 46 | 烤面包 · 随机<br>[`make_toast_random`](dojo_rules/tasks/make_toast_random.py) | [1](assets/previews/make_toast_random_0.png) · [2](assets/previews/make_toast_random_1.png) · [3](assets/previews/make_toast_random_2.png) | 分步 | 1400 | 从架子上取两片面包，分别放入烤面包机两槽，再压下手柄。 |
| 47 | 物品装箱 · 随机<br>[`pack_objects_into_box_random`](dojo_rules/tasks/pack_objects_into_box_random.py) | [1](assets/previews/pack_objects_into_box_random_0.png) · [2](assets/previews/pack_objects_into_box_random_1.png) · [3](assets/previews/pack_objects_into_box_random_2.png) | 分步 | 1300 | 将所有物品正面朝左放进盒子。 |
| 48 | 倒水入杯 · 随机<br>[`pour_liquid_into_cup_random`](dojo_rules/tasks/pour_liquid_into_cup_random.py) | [1](assets/previews/pour_liquid_into_cup_random_0.png) · [2](assets/previews/pour_liquid_into_cup_random_1.png) · [3](assets/previews/pour_liquid_into_cup_random_2.png) | 通过制 | 400 | 拿起瓶子，把液体倒进杯子，再将瓶子扶正。 |
| 49 | 推 T 对齐 · 随机<br>[`push_T_random`](dojo_rules/tasks/push_T_random.py) | [1](assets/previews/push_T_random_0.png) · [2](assets/previews/push_T_random_1.png) · [3](assets/previews/push_T_random_2.png) | 通过制 | 600 | 把蓝色 T 推到灰色轮廓上，不可抬起，最后双臂归位。 |
| 50 | 套娃排序 · 随机<br>[`sort_nesting_dolls_by_size_random`](dojo_rules/tasks/sort_nesting_dolls_by_size_random.py) | [1](assets/previews/sort_nesting_dolls_by_size_random_0.png) · [2](assets/previews/sort_nesting_dolls_by_size_random_1.png) · [3](assets/previews/sort_nesting_dolls_by_size_random_2.png) | 通过制 | 1050 | 从左到右按从小到大给五个套娃排序。 |
| 51 | 自由叠块 · 随机<br>[`stack_blocks_random`](dojo_rules/tasks/stack_blocks_random.py) | [1](assets/previews/stack_blocks_random_0.png) · [2](assets/previews/stack_blocks_random_1.png) · [3](assets/previews/stack_blocks_random_2.png) | 分步 | 550 | 把三个方块叠成一摞，顺序不限，最后双臂归位。 |
| 52 | 叠碗 · 随机<br>[`stack_bowls_random`](dojo_rules/tasks/stack_bowls_random.py) | [1](assets/previews/stack_bowls_random_0.png) · [2](assets/previews/stack_bowls_random_1.png) · [3](assets/previews/stack_bowls_random_2.png) | 分步 | 800 | 将三只碗正向套叠在一起，最后双臂归位。 |
| 53 | 收电脑耳机 · 随机<br>[`store_laptop_and_headphones_random`](dojo_rules/tasks/store_laptop_and_headphones_random.py) | [1](assets/previews/store_laptop_and_headphones_random_0.png) · [2](assets/previews/store_laptop_and_headphones_random_1.png) · [3](assets/previews/store_laptop_and_headphones_random_2.png) | 分步 | 800 | 先挂好耳机，把笔记本电脑合上，再竖放进收纳架。 |
| 54 | 扫方块 · 随机<br>[`sweep_blocks_random`](dojo_rules/tasks/sweep_blocks_random.py) | [1](assets/previews/sweep_blocks_random_0.png) · [2](assets/previews/sweep_blocks_random_1.png) · [3](assets/previews/sweep_blocks_random_2.png) | 通过制 | 1000 | 捡起扫帚交给右臂，配合簸箕把物品扫入。 |

[场景检查明细](docs/validation/audit.jsonl) · [源码核对记录](docs/validation/rules.json) · [键盘和场景测试记录](docs/validation/tests.txt)
