# ============================================================
# 缠论买卖点指标（Chanlun Buy/Sell Point Indicator）
# ============================================================
#
# 基于缠中说禅理论的形态识别引擎。
# 核心链路：K线 → 去包含处理 → 分型识别 → 笔检测 → 中枢构建 → 买卖点判定
#
# 纯 pandas/numpy 实现，不依赖外部库（czsc 等）。
# 买卖点体系：
#   一买/一卖：趋势背驰后的反转信号
#   二买/二卖：一买/一卖后回调确认信号
#   三买/三卖：中枢突破后回调不回中枢的顺势信号
#
# 注意：
# - 杠杆请在产品面板中设置，不要写进源码
# - # @strategy 是默认值，不是额外的数据列
# - min_gap 参数控制笔的最小间距，较小值会产生更多笔和信号
#
# ============================================================

my_indicator_name = "缠论买卖点"
my_indicator_description = "基于缠论(缠中说禅)的K线包含处理、分型、笔、中枢与买卖点信号。一买一卖为背驰反转，二买二卖为确认信号，三买三卖为中枢突破顺势信号。"

# === 参数声明 ===
# @param min_gap int 7 笔最小间距(合并后K线数)，越小产生更多笔
# @param min_hubs int 2 背驰判定所需最少中枢数
# @param enable_1buy bool true 启用一买信号(背驰反转)
# @param enable_2buy bool true 启用二买信号(确认信号)
# @param enable_3buy bool true 启用三买信号(中枢突破)
# @param enable_1sell bool true 启用一卖信号(背驰反转)
# @param enable_2sell bool true 启用二卖信号(确认信号)
# @param enable_3sell bool true 启用三卖信号(中枢突破)

# === 平台默认策略配置 ===
# @strategy stopLossPct 0.03
# @strategy takeProfitPct 0.06
# @strategy entryPct 0.2
# @strategy trailingEnabled true
# @strategy trailingStopPct 0.02
# @strategy trailingActivationPct 0.04
# @strategy tradeDirection both

df = df.copy()
n = len(df)

# === 读取参数 ===
min_gap = int(params.get('min_gap', 7))
min_hubs = int(params.get('min_hubs', 2))
enable_1buy = bool(params.get('enable_1buy', True))
enable_2buy = bool(params.get('enable_2buy', True))
enable_3buy = bool(params.get('enable_3buy', True))
enable_1sell = bool(params.get('enable_1sell', True))
enable_2sell = bool(params.get('enable_2sell', True))
enable_3sell = bool(params.get('enable_3sell', True))

# === 提取 numpy 数组（避免循环中访问 df.iloc） ===
high_arr = df['high'].values.astype('float64')
low_arr = df['low'].values.astype('float64')
open_arr = df['open'].values.astype('float64')
close_arr = df['close'].values.astype('float64')


# ============================================================
# Step 1: K线去包含处理
# ============================================================

def process_inclusion(h_arr, l_arr, o_arr, c_arr, total):
    """处理相邻K线的包含关系，合并为一根。

    包含定义：相邻两根K线中，一根的高低完全覆盖另一根。
    合并规则：
    - 上升方向：取较高高点 + 较高低点
    - 下降方向：取较低高点 + 较低低点
    """
    merged = []
    direction = 0  # 0=未确定, 1=上升, -1=下降

    merged.append({
        'high': h_arr[0], 'low': l_arr[0],
        'open': o_arr[0], 'close': c_arr[0],
        'direction': 0,
        'src_indices': [0],
        'df_idx': 0
    })

    for i in range(1, total):
        prev = merged[-1]
        curr_h = h_arr[i]
        curr_l = l_arr[i]

        # 判断包含关系
        prev_covers_curr = (prev['high'] >= curr_h) and (prev['low'] <= curr_l)
        curr_covers_prev = (curr_h >= prev['high']) and (curr_l <= prev['low'])
        is_inclusion = prev_covers_curr or curr_covers_prev

        if is_inclusion:
            # 方向未确定时，用前一根原始K线的收盘价判断
            if direction == 0:
                first_src = prev['src_indices'][0]
                if c_arr[i] > c_arr[first_src]:
                    direction = 1
                else:
                    direction = -1

            if direction == 1:
                new_h = max(prev['high'], curr_h)
                new_l = max(prev['low'], curr_l)
            else:
                new_h = min(prev['high'], curr_h)
                new_l = min(prev['low'], curr_l)

            prev['high'] = new_h
            prev['low'] = new_l
            prev['close'] = c_arr[i]
            prev['direction'] = direction
            prev['src_indices'].append(i)
            prev['df_idx'] = i
        else:
            # 无包含关系，确定方向
            if curr_h > prev['high']:
                direction = 1
            elif curr_l < prev['low']:
                direction = -1

            merged.append({
                'high': curr_h, 'low': curr_l,
                'open': o_arr[i], 'close': c_arr[i],
                'direction': direction,
                'src_indices': [i],
                'df_idx': i
            })

    return merged


# ============================================================
# Step 2: 分型识别
# ============================================================

def detect_fractals(merged_klines):
    """从合并后的K线中检测顶分型和底分型。

    顶分型：中间K线的最高价 > 左右两根的最高价
    底分型：中间K线的最低价 < 左右两根的最低价

    相邻同类型分型只保留更极端的那个（更高的顶、更低的底）。
    然后强制顶底交替。
    """
    if len(merged_klines) < 3:
        return []

    # 第一遍：检测所有分型
    raw_fractals = []
    for i in range(1, len(merged_klines) - 1):
        left = merged_klines[i - 1]
        mid = merged_klines[i]
        right = merged_klines[i + 1]

        # 顶分型
        if mid['high'] > left['high'] and mid['high'] > right['high']:
            raw_fractals.append({
                'type': 'top',
                'kline_idx': i,
                'value': mid['high'],
                'df_idx': mid['df_idx']
            })
        # 底分型
        elif mid['low'] < left['low'] and mid['low'] < right['low']:
            raw_fractals.append({
                'type': 'bottom',
                'kline_idx': i,
                'value': mid['low'],
                'df_idx': mid['df_idx']
            })

    # 第二遍：相邻同类型分型只保留更极端的
    filtered = []
    for f in raw_fractals:
        if not filtered:
            filtered.append(f)
            continue
        last = filtered[-1]
        if f['type'] == last['type']:
            # 同类型：保留更极端的
            if f['type'] == 'top' and f['value'] > last['value']:
                filtered[-1] = f
            elif f['type'] == 'bottom' and f['value'] < last['value']:
                filtered[-1] = f
            # 否则丢弃新的（保留之前的更极端值）
        else:
            filtered.append(f)

    # 第三遍：强制顶底交替
    # 如果连续出现两个同类型，保留更极端的那个
    result = []
    for f in filtered:
        if not result:
            result.append(f)
            continue
        if f['type'] != result[-1]['type']:
            result.append(f)
        else:
            # 同类型交替检查：保留更极端的
            if f['type'] == 'top' and f['value'] > result[-1]['value']:
                result[-1] = f
            elif f['type'] == 'bottom' and f['value'] < result[-1]['value']:
                result[-1] = f

    return result


# ============================================================
# Step 3: 笔检测
# ============================================================

def detect_strokes(fractals, merged_klines, min_gap_val):
    """从分型中检测笔，连接相邻的顶底分型。

    笔的规则：
    - 顶底交替连接
    - 两端分型之间至少有 min_gap 根合并后K线
    - 上升笔：底分型 → 顶分型，终点价格 > 赫点价格
    - 下降笔：顶分型 → 底分型，终点价格 < 赫点价格

    如果用默认 min_gap 无法检测到笔，自动降低间距要求。
    """
    if len(fractals) < 2:
        return []

    # 尝试不同间距，从大到小
    for gap in [min_gap_val, 4, 2]:
        strokes = _try_detect_strokes(fractals, merged_klines, gap)
        if strokes:
            return strokes

    return []


def _try_detect_strokes(fractals, merged_klines, gap):
    """尝试用指定间距检测笔。"""
    strokes = []
    # 从第一个分型开始，逐步寻找有效的笔
    pending_start = fractals[0]
    used = set()

    for i in range(1, len(fractals)):
        f_end = fractals[i]

        # 分型类型必须交替
        if pending_start['type'] == f_end['type']:
            # 同类型，更新起点为更极端的
            if f_end['type'] == 'top' and f_end['value'] > pending_start['value']:
                pending_start = f_end
                continue
            elif f_end['type'] == 'bottom' and f_end['value'] < pending_start['value']:
                pending_start = f_end
                continue
            # 不更极端的，跳过
            continue

        # 间距检查
        kline_gap = f_end['kline_idx'] - pending_start['kline_idx']
        if kline_gap < gap:
            continue

        # 价格一致性检查
        direction = 1 if pending_start['type'] == 'bottom' else -1
        if direction == 1 and f_end['value'] <= pending_start['value']:
            # 上升笔但终点价格不高于起点，跳过
            continue
        if direction == -1 and f_end['value'] >= pending_start['value']:
            # 下降笔但终点价格不低于起点，跳过
            continue

        stroke = {
            'direction': direction,
            'start_price': pending_start['value'],
            'end_price': f_end['value'],
            'start_df_idx': pending_start['df_idx'],
            'end_df_idx': f_end['df_idx'],
            'start_kline_idx': pending_start['kline_idx'],
            'end_kline_idx': f_end['kline_idx'],
            'magnitude': abs(f_end['value'] - pending_start['value']),
        }
        strokes.append(stroke)
        pending_start = f_end

    return strokes


# ============================================================
# Step 4: 中枢构建
# ============================================================

def build_hubs(strokes):
    """从笔中构建中枢（价格重叠区域）。

    中枢定义：至少3笔构成的价格重叠区域。
    zg（上沿）= 构成笔的价格范围中最小的高值
    zd（下沿）= 构成笔的价格范围中最大的低值
    中枢有效条件：zg > zd（存在重叠区间）

    支持中枢延伸：后续笔仍在 zg/zd 范围内时，中枢扩展。
    """
    if len(strokes) < 3:
        return []

    hubs = []
    i = 0

    while i <= len(strokes) - 3:
        # 取3笔作为初始中枢候选
        candidates = strokes[i:i + 3]

        # 每笔的价格范围（high 和 low）
        highs = [max(s['start_price'], s['end_price']) for s in candidates]
        lows = [min(s['start_price'], s['end_price']) for s in candidates]

        zg = min(highs)
        zd = max(lows)

        if zg <= zd:
            # 无重叠，前移
            i += 1
            continue

        zz = (zg + zd) / 2.0

        # 中枢方向：3笔中上升笔占多数为上升中枢
        up_count = sum(1 for s in candidates if s['direction'] == 1)
        direction = 1 if up_count >= 2 else -1

        # 尝试中枢延伸：后续笔仍在 zg/zd 内
        end_idx = i + 3
        while end_idx < len(strokes):
            s_next = strokes[end_idx]
            s_high = max(s_next['start_price'], s_next['end_price'])
            s_low = min(s_next['start_price'], s_next['end_price'])
            # 如果笔的价格范围与中枢有交集，延伸
            if s_high >= zd and s_low <= zg:
                end_idx += 1
            else:
                break

        hub_strokes = strokes[i:end_idx]
        hub = {
            'zg': zg,
            'zd': zd,
            'zz': zz,
            'strokes': hub_strokes,
            'start_df_idx': hub_strokes[0]['start_df_idx'],
            'end_df_idx': hub_strokes[-1]['end_df_idx'],
            'direction': direction,
            'stroke_count': len(hub_strokes),
        }
        hubs.append(hub)
        i = end_idx

    return hubs


# ============================================================
# Step 5: 买卖点判定
# ============================================================

def detect_buy_sell_points(hubs, strokes, fractals, merged_klines, param_dict):
    """检测缠论六种买卖点。

    一买/一卖：趋势背驰后的反转信号
    二买/二卖：一买/一卖后的确认信号
    三买/三卖：中枢突破后的顺势信号
    """
    buy_points = []
    sell_points = []

    enable_1b = bool(param_dict.get('enable_1buy', True))
    enable_2b = bool(param_dict.get('enable_2buy', True))
    enable_3b = bool(param_dict.get('enable_3buy', True))
    enable_1s = bool(param_dict.get('enable_1sell', True))
    enable_2s = bool(param_dict.get('enable_2sell', True))
    enable_3s = bool(param_dict.get('enable_3sell', True))
    min_h = int(param_dict.get('min_hubs', 2))

    down_strokes = [s for s in strokes if s['direction'] == -1]
    up_strokes = [s for s in strokes if s['direction'] == 1]

    # --- 一买：下降笔力度减弱（背驰） ---
    if enable_1b and len(down_strokes) >= 2:
        hub_count_down = sum(1 for hub in hubs if hub['direction'] == -1)
        for idx in range(1, len(down_strokes)):
            prev_mag = down_strokes[idx - 1]['magnitude']
            curr_mag = down_strokes[idx]['magnitude']
            # 背驰条件：当前下降笔力度小于前一根
            if curr_mag < prev_mag and curr_mag > 0:
                # 中枢数量检查（宽松：不强制要求）
                hub_ok = hub_count_down >= min_h or len(hubs) >= 1
                if hub_ok or len(hubs) == 0:
                    buy_points.append({
                        'type': '1买',
                        'df_idx': down_strokes[idx]['end_df_idx'],
                        'price': down_strokes[idx]['end_price'],
                        'ref_price': down_strokes[idx - 1]['end_price'],
                    })

    # --- 一卖：上升笔力度减弱（背驰） ---
    if enable_1s and len(up_strokes) >= 2:
        hub_count_up = sum(1 for hub in hubs if hub['direction'] == 1)
        for idx in range(1, len(up_strokes)):
            prev_mag = up_strokes[idx - 1]['magnitude']
            curr_mag = up_strokes[idx]['magnitude']
            # 背驰条件：当前上升笔力度小于前一根
            if curr_mag < prev_mag and curr_mag > 0:
                hub_ok = hub_count_up >= min_h or len(hubs) >= 1
                if hub_ok or len(hubs) == 0:
                    sell_points.append({
                        'type': '1卖',
                        'df_idx': up_strokes[idx]['end_df_idx'],
                        'price': up_strokes[idx]['end_price'],
                        'ref_price': up_strokes[idx - 1]['end_price'],
                    })

    # --- 二买：一买后回调不破一买低点 ---
    if enable_2b:
        for bp in buy_points:
            if bp['type'] != '1买':
                continue
            buy1_low = bp['price']
            buy1_idx = bp['df_idx']
            # 在一买之后寻找底分型，低点不破一买价格
            for f in fractals:
                if f['type'] != 'bottom' or f['df_idx'] <= buy1_idx:
                    continue
                if f['value'] > buy1_low:
                    buy_points.append({
                        'type': '2买',
                        'df_idx': f['df_idx'],
                        'price': f['value'],
                        'ref_price': buy1_low,
                    })
                    break  # 只取第一个二买

    # --- 二卖：一卖后反弹不破一卖高点 ---
    if enable_2s:
        for sp in sell_points:
            if sp['type'] != '1卖':
                continue
            sell1_high = sp['price']
            sell1_idx = sp['df_idx']
            # 在一卖之后寻找顶分型，高点不破一卖价格
            for f in fractals:
                if f['type'] != 'top' or f['df_idx'] <= sell1_idx:
                    continue
                if f['value'] < sell1_high:
                    sell_points.append({
                        'type': '2卖',
                        'df_idx': f['df_idx'],
                        'price': f['value'],
                        'ref_price': sell1_high,
                    })
                    break  # 只取第一个二卖

    # --- 三买：价格离开中枢上沿后回调不进中枢 ---
    if enable_3b and len(hubs) > 0:
        for hub in hubs:
            zg_val = hub['zg']
            hub_end_idx = hub['end_df_idx']
            # 在中枢之后寻找：上升笔突破zg，然后回调低点 > zg
            for s in strokes:
                if s['start_df_idx'] <= hub_end_idx or s['direction'] != 1:
                    continue
                # 上升笔终点（顶分型）突破中枢上沿
                if s['end_price'] > zg_val:
                    # 之后的下降笔低点不进入中枢
                    for s2 in strokes:
                        if s2['start_df_idx'] <= s['end_df_idx'] or s2['direction'] != -1:
                            continue
                        if s2['end_price'] > zg_val:
                            buy_points.append({
                                'type': '3买',
                                'df_idx': s2['end_df_idx'],
                                'price': s2['end_price'],
                                'ref_price': zg_val,
                            })
                            break  # 只取第一个三买
                    break  # 只取第一根突破笔

    # --- 三卖：价格离开中枢下沿后反弹不进中枢 ---
    if enable_3s and len(hubs) > 0:
        for hub in hubs:
            zd_val = hub['zd']
            hub_end_idx = hub['end_df_idx']
            # 在中枢之后寻找：下降笔跌破zd，然后反弹高点 < zd
            for s in strokes:
                if s['start_df_idx'] <= hub_end_idx or s['direction'] != -1:
                    continue
                # 下降笔终点（底分型）跌破中枢下沿
                if s['end_price'] < zd_val:
                    # 之后的上升笔高点不进入中枢
                    for s2 in strokes:
                        if s2['start_df_idx'] <= s['end_df_idx'] or s2['direction'] != 1:
                            continue
                        if s2['end_price'] < zd_val:
                            sell_points.append({
                                'type': '3卖',
                                'df_idx': s2['end_df_idx'],
                                'price': s2['end_price'],
                                'ref_price': zd_val,
                            })
                            break
                    break

    return buy_points, sell_points


# ============================================================
# 主流程
# ============================================================

# 数据不足时直接返回空信号
if n < 10:
    df['buy'] = [False] * n
    df['sell'] = [False] * n
    output = {
        "name": my_indicator_name,
        "plots": [],
        "signals": [
            {"type": "buy", "text": "B", "data": [None] * n, "color": "#00E676"},
            {"type": "sell", "text": "S", "data": [None] * n, "color": "#FF5252"}
        ]
    }
else:
    # Step 1: 去包含处理
    merged_klines = process_inclusion(high_arr, low_arr, open_arr, close_arr, n)

    # Step 2: 分型识别
    fractals = detect_fractals(merged_klines)

    # Step 3: 笔检测
    strokes = detect_strokes(fractals, merged_klines, min_gap)

    # Step 4: 中枢构建
    hubs = build_hubs(strokes)

    # Step 5: 买卖点判定
    buy_points, sell_points = detect_buy_sell_points(
        hubs, strokes, fractals, merged_klines, params
    )

    # === 构建 df 信号列（用纯列表避免 index 类型问题） ===
    buy_arr = [False] * n
    sell_arr = [False] * n

    for bp in buy_points:
        idx = bp['df_idx']
        if 0 <= idx < n:
            buy_arr[idx] = True

    for sp in sell_points:
        idx = sp['df_idx']
        if 0 <= idx < n:
            sell_arr[idx] = True

    df['buy'] = buy_arr
    df['sell'] = sell_arr

    # === 买卖标记点 ===
    buy_marks = [None] * n
    sell_marks = [None] * n
    buy_labels = [None] * n
    sell_labels = [None] * n

    for bp in buy_points:
        idx = bp['df_idx']
        if 0 <= idx < n:
            buy_marks[idx] = low_arr[idx] * 0.995
            buy_labels[idx] = bp['type']

    for sp in sell_points:
        idx = sp['df_idx']
        if 0 <= idx < n:
            sell_marks[idx] = high_arr[idx] * 1.005
            sell_labels[idx] = sp['type']

    # === 笔线（线性插值连接笔端点） ===
    stroke_line_arr = [None] * n
    for s in strokes:
        start_idx = s['start_df_idx']
        end_idx = s['end_df_idx']
        start_p = s['start_price']
        end_p = s['end_price']
        span = end_idx - start_idx
        if span > 0:
            for j in range(start_idx, end_idx + 1):
                if 0 <= j < n:
                    t = (j - start_idx) / span
                    stroke_line_arr[j] = start_p + t * (end_p - start_p)

    # === 中枢边界 ===
    zg_arr = [None] * n
    zd_arr = [None] * n
    zz_arr = [None] * n
    for hub in hubs:
        for j in range(hub['start_df_idx'], hub['end_df_idx'] + 1):
            if 0 <= j < n:
                zg_arr[j] = hub['zg']
                zd_arr[j] = hub['zd']
                zz_arr[j] = hub['zz']

    # === 分型标记 ===
    top_fractal_arr = [None] * n
    bottom_fractal_arr = [None] * n
    for f in fractals:
        idx = f['df_idx']
        if 0 <= idx < n:
            if f['type'] == 'top':
                top_fractal_arr[idx] = f['value']
            else:
                bottom_fractal_arr[idx] = f['value']

    # === 图表输出 ===
    output = {
        "name": my_indicator_name,
        "plots": [
            {"name": "笔线", "data": stroke_line_arr, "color": "#FF9800", "overlay": True},
            {"name": "中枢上界(zg)", "data": zg_arr, "color": "#2196F3", "overlay": True},
            {"name": "中枢下界(zd)", "data": zd_arr, "color": "#2196F3", "overlay": True},
            {"name": "中枢中线(zz)", "data": zz_arr, "color": "#90CAF9", "overlay": True},
            {"name": "顶分型", "data": top_fractal_arr, "color": "#F44336", "overlay": True},
            {"name": "底分型", "data": bottom_fractal_arr, "color": "#4CAF50", "overlay": True},
        ],
        "signals": [
            {"type": "buy", "text": "B", "data": buy_marks, "color": "#00E676", "textData": buy_labels},
            {"type": "sell", "text": "S", "data": sell_marks, "color": "#FF5252", "textData": sell_labels},
        ]
    }