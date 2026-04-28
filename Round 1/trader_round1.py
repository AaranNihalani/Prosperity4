from typing import Dict, List
import json
import importlib.util
import math
from pathlib import Path

try:
    from datamodel import Order, OrderDepth, TradingState
except ModuleNotFoundError:
    datamodel_path = Path(__file__).with_name("datamodel.py")
    spec = importlib.util.spec_from_file_location("datamodel", datamodel_path)
    datamodel = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(datamodel)
    Order = datamodel.Order
    OrderDepth = datamodel.OrderDepth
    TradingState = datamodel.TradingState


POSITION_LIMITS = {
    "ASH_COATED_OSMIUM": 80,
    "INTARIAN_PEPPER_ROOT": 80,
}

OSMIUM_ANCHOR = 10000.0
PEPPER_BUCKET = 1000
PEPPER_DAY0_CURVE = [
    11998.7, 12001.7, 12002.95, 12004.55, 12004.6, 12004.75, 12005.55, 12007.45, 12007.8, 12008.9,
    12010.3, 12011.05, 12012.45, 12013.15, 12014.3, 12015.5, 12016.611, 12015.7, 12018.45, 12019.4,
    12021.5, 12021.8, 12022.05, 12021.6, 12022.55, 12024.65, 12026.3, 12025.55, 12026.6, 12029.95,
    12029.8, 12030.9, 12032.15, 12033.611, 12036.7, 12035.65, 12035.55, 12037.05, 12039.85, 12038.2,
    12040.65, 12040.45, 12042.6, 12043.95, 12043.35, 12045.6, 12047.4, 12046.15, 12048.6, 12050.55,
    12050.95, 12051.35, 12053.25, 12053.9, 12054.8, 12054.056, 12055.5, 12057.95, 12058.15, 12059.4,
    12061.3, 12060.4, 12064.55, 12062.95, 12064.6, 12065.6, 12066.3, 12066.65, 12068.15, 12068.65,
    12069.8, 12070.15, 12072.45, 12074.2, 12074.6, 12074.95, 12076.15, 12076.75, 12078.3, 12078.95,
    12080.35, 12081.0, 12081.65, 12083.111, 12085.75, 12085.1, 12087.4, 12086.75, 12088.8, 12089.75,
    12089.8, 12090.8, 12093.1, 12094.05, 12093.75, 12096.7, 12096.4, 12097.45, 12099.4, 12099.1,
    12101.3, 12101.85, 12100.45, 12103.45, 12104.6, 12105.15, 12106.65, 12108.55, 12108.0, 12107.667,
    12109.8, 12111.0, 12112.45, 12114.75, 12114.3, 12115.6, 12116.75, 12116.2, 12117.8, 12118.5,
    12119.95, 12121.0, 12122.95, 12123.2, 12124.75, 12124.35, 12125.0, 12127.95, 12128.6, 12129.1,
    12128.85, 12131.75, 12131.5, 12133.3, 12132.0, 12135.5, 12136.75, 12137.0, 12139.25, 12139.85,
    12141.45, 12142.3, 12141.8, 12144.25, 12145.25, 12145.333, 12146.4, 12147.65, 12148.4, 12150.55,
    12151.1, 12151.3, 12152.15, 12155.05, 12154.45, 12156.0, 12157.25, 12158.25, 12158.45, 12159.3,
    12160.15, 12162.3, 12162.15, 12163.15, 12165.45, 12165.5, 12166.4, 12167.6, 12167.65, 12170.1,
    12170.95, 12169.65, 12173.9, 12173.222, 12174.8, 12174.95, 12176.45, 12178.05, 12178.55, 12178.6,
    12181.2, 12181.0, 12182.0, 12183.3, 12185.0, 12184.8, 12185.95, 12186.6, 12189.5, 12189.6,
    12190.55, 12190.7, 12192.5, 12193.95, 12196.0, 12195.8, 12196.55, 12197.75, 12197.8, 12199.45,
    12200.55, 12201.2, 12202.15, 12203.6, 12204.3, 12205.3, 12206.8, 12208.222, 12208.0, 12209.95,
    12211.6, 12212.1, 12213.1, 12215.9, 12214.15, 12215.0, 12215.85, 12218.05, 12219.45, 12218.95,
    12220.45, 12221.0, 12223.25, 12223.3, 12224.6, 12225.8, 12227.45, 12228.25, 12228.45, 12228.9,
    12230.95, 12233.05, 12232.3, 12233.2, 12235.25, 12233.95, 12235.5, 12236.8, 12238.8, 12238.9,
    12241.25, 12241.3, 12243.3, 12243.6, 12244.9, 12244.65, 12246.8, 12246.35, 12247.45, 12249.3,
    12249.45, 12252.1, 12251.35, 12253.8, 12255.9, 12254.8, 12256.3, 12257.45, 12258.0, 12259.6,
    12260.05, 12260.8, 12263.6, 12263.45, 12265.95, 12263.8, 12263.45, 12267.05, 12270.35, 12269.4,
    12270.25, 12270.95, 12271.85, 12274.65, 12275.7, 12275.0, 12274.45, 12278.75, 12278.45, 12279.45,
    12279.75, 12281.75, 12282.95, 12283.3, 12283.75, 12285.95, 12286.3, 12287.05, 12288.3, 12290.1,
    12292.45, 12291.35, 12293.1, 12293.1, 12293.85, 12294.45, 12295.95, 12296.9, 12298.3, 12299.45,
    12299.3, 12300.8, 12302.056, 12303.65, 12305.15, 12305.9, 12305.15, 12307.6, 12308.5, 12308.75,
    12309.95, 12311.95, 12313.15, 12312.85, 12315.05, 12316.05, 12316.3, 12318.95, 12318.3, 12319.75,
    12320.0, 12321.15, 12321.8, 12323.45, 12325.1, 12324.95, 12325.15, 12326.6, 12328.15, 12328.95,
    12331.0, 12332.3, 12332.75, 12334.3, 12334.3, 12335.25, 12337.45, 12337.15, 12339.056, 12339.45,
    12339.7, 12340.8, 12343.35, 12343.3, 12344.6, 12345.45, 12346.05, 12347.75, 12348.25, 12349.15,
    12350.65, 12351.4, 12352.25, 12353.15, 12353.5, 12356.1, 12357.0, 12359.5, 12359.3, 12360.45,
    12360.95, 12361.0, 12362.3, 12363.9, 12363.2, 12365.5, 12366.1, 12367.5, 12369.05, 12369.65,
    12370.6, 12372.9, 12371.7, 12373.15, 12375.1, 12375.9, 12377.4, 12377.65, 12377.65, 12378.95,
    12381.85, 12381.05, 12382.15, 12382.05, 12384.45, 12385.9, 12387.1, 12388.7, 12387.65, 12389.15,
    12390.7, 12391.45, 12392.8, 12393.75, 12392.9, 12394.05, 12396.15, 12396.25, 12399.75, 12399.4,
    12400.35, 12402.8, 12404.65, 12403.55, 12404.45, 12404.1, 12405.85, 12406.6, 12407.9, 12408.55,
    12410.0, 12409.5, 12412.25, 12413.65, 12414.45, 12414.6, 12416.3, 12416.7, 12418.6, 12418.4,
    12419.8, 12422.25, 12422.45, 12423.6, 12423.25, 12424.3, 12427.6, 12427.45, 12427.65, 12430.0,
    12431.75, 12431.65, 12432.5, 12433.15, 12433.05, 12434.9, 12437.25, 12437.3, 12438.45, 12439.9,
    12439.75, 12441.95, 12441.6, 12442.7, 12445.5, 12445.4, 12445.8, 12447.9, 12447.8, 12449.3,
    12449.2, 12451.75, 12451.45, 12452.45, 12453.75, 12455.6, 12455.95, 12457.3, 12457.75, 12459.15,
    12461.6, 12461.3, 12463.6, 12464.4, 12464.45, 12463.55, 12468.15, 12468.1, 12467.6, 12469.45,
    12470.5, 12471.65, 12472.3, 12474.1, 12475.8, 12476.05, 12476.75, 12477.6, 12477.65, 12479.9,
    12481.4, 12481.45, 12482.25, 12483.05, 12485.65, 12486.1, 12486.75, 12488.2, 12490.0, 12489.55,
    12491.1, 12492.45, 12491.75, 12493.75, 12493.75, 12496.35, 12495.95, 12497.15, 12498.6, 12500.45,
    12500.45, 12501.45, 12502.95, 12503.4, 12504.25, 12505.3, 12506.3, 12508.25, 12508.8, 12509.3,
    12509.8, 12512.45, 12510.75, 12513.95, 12513.25, 12515.95, 12515.25, 12517.3, 12518.05, 12517.95,
    12520.25, 12520.0, 12521.4, 12524.5, 12525.0, 12525.95, 12526.65, 12527.3, 12528.6, 12528.75,
    12531.15, 12530.75, 12532.45, 12533.65, 12534.75, 12534.25, 12537.0, 12536.9, 12538.75, 12539.75,
    12541.25, 12540.8, 12544.35, 12542.833, 12544.45, 12544.8, 12545.5, 12546.9, 12549.1, 12549.25,
    12550.9, 12551.3, 12553.15, 12554.9, 12553.95, 12555.85, 12557.4, 12558.15, 12558.5, 12558.7,
    12560.05, 12562.15, 12561.5, 12562.85, 12564.6, 12566.7, 12565.25, 12566.8, 12568.85, 12569.45,
    12570.55, 12571.45, 12572.6, 12573.6, 12574.1, 12575.6, 12576.45, 12578.15, 12578.2, 12580.05,
    12578.4, 12580.7, 12583.25, 12583.55, 12583.7, 12585.3, 12587.278, 12587.1, 12588.05, 12589.45,
    12591.5, 12591.15, 12593.15, 12593.3, 12594.65, 12594.722, 12596.3, 12597.45, 12598.6, 12600.4,
    12600.4, 12600.45, 12602.3, 12603.5, 12604.3, 12605.1, 12605.4, 12608.6, 12606.556, 12610.25,
    12611.35, 12611.3, 12611.35, 12613.8, 12614.3, 12617.15, 12616.4, 12617.85, 12617.9, 12619.65,
    12620.5, 12621.95, 12622.35, 12624.9, 12625.15, 12625.55, 12625.6, 12626.55, 12629.0, 12629.05,
    12630.45, 12630.4, 12632.9, 12633.1, 12633.8, 12634.611, 12635.75, 12637.8, 12637.8, 12638.8,
    12640.15, 12640.75, 12642.75, 12643.05, 12644.95, 12645.1, 12646.3, 12647.3, 12650.05, 12650.3,
    12649.75, 12650.85, 12653.0, 12652.8, 12654.45, 12656.95, 12655.667, 12656.85, 12658.6, 12659.95,
    12661.0, 12663.15, 12663.5, 12663.3, 12663.95, 12666.15, 12667.15, 12667.45, 12669.0, 12669.2,
    12669.9, 12671.15, 12672.75, 12673.35, 12675.15, 12676.55, 12677.6, 12677.25, 12679.35, 12678.45,
    12680.15, 12682.05, 12680.75, 12682.95, 12684.4, 12686.3, 12686.95, 12686.55, 12687.95, 12690.25,
    12689.55, 12691.25, 12692.625, 12696.65, 12693.95, 12695.6, 12698.7, 12698.3, 12698.6, 12699.6,
    12700.95, 12701.6, 12702.0, 12705.5, 12704.8, 12706.25, 12706.3, 12707.75, 12708.45, 12711.65,
    12710.25, 12711.45, 12713.65, 12714.15, 12714.45, 12714.95, 12716.8, 12718.3, 12718.05, 12718.1,
    12720.15, 12722.65, 12722.05, 12723.1, 12724.25, 12723.45, 12726.3, 12727.45, 12729.389, 12729.7,
    12730.8, 12731.3, 12731.5, 12733.45, 12733.5, 12736.5, 12735.7, 12737.85, 12738.4, 12739.0,
    12740.65, 12741.8, 12742.6, 12741.85, 12744.2, 12745.85, 12746.2, 12747.0, 12749.55, 12750.3,
    12750.15, 12751.85, 12752.611, 12753.75, 12753.8, 12755.95, 12755.8, 12756.75, 12759.45, 12759.5,
    12760.6, 12762.25, 12763.25, 12762.55, 12764.8, 12765.75, 12766.6, 12767.3, 12768.6, 12770.45,
    12770.65, 12771.75, 12772.5, 12773.9, 12774.5, 12775.75, 12776.6, 12777.6, 12779.5, 12779.85,
    12780.3, 12781.95, 12782.45, 12783.45, 12784.25, 12785.6, 12785.9, 12786.6, 12788.5, 12788.65,
    12789.95, 12790.7, 12791.25, 12791.75, 12794.1, 12795.15, 12797.6, 12797.25, 12798.0, 12799.15,
    12799.65, 12801.65, 12803.1, 12803.6, 12804.25, 12805.3, 12806.5, 12807.3, 12810.1, 12809.6,
    12810.15, 12812.05, 12812.6, 12814.0, 12813.45, 12815.2, 12816.65, 12816.95, 12817.8, 12819.45,
    12820.6, 12822.65, 12821.95, 12823.3, 12824.05, 12824.55, 12826.65, 12828.1, 12828.45, 12830.1,
    12830.45, 12831.95, 12831.7, 12832.5, 12834.6, 12835.8, 12836.3, 12838.1, 12839.0, 12838.3,
    12840.7, 12842.35, 12842.95, 12843.5, 12844.6, 12843.55, 12847.85, 12847.2, 12848.3, 12850.65,
    12849.2, 12850.8, 12853.15, 12853.45, 12854.75, 12855.6, 12857.85, 12857.1, 12858.1, 12860.85,
    12860.9, 12860.95, 12864.3, 12863.85, 12866.1, 12865.95, 12866.4, 12865.35, 12867.7, 12869.25,
    12871.7, 12872.65, 12870.95, 12873.6, 12873.1, 12874.75, 12875.7, 12877.3, 12878.95, 12879.5,
    12880.6, 12881.25, 12883.3, 12883.95, 12885.5, 12884.05, 12886.85, 12887.0, 12888.1, 12890.85,
    12890.0, 12890.4, 12892.6, 12893.05, 12894.15, 12895.55, 12895.3, 12900.55, 12896.9, 12899.15,
    12900.6, 12899.95, 12903.1, 12903.9, 12904.05, 12905.65, 12908.5, 12908.85, 12908.55, 12908.55,
    12909.2, 12911.8, 12911.3, 12913.9, 12914.0, 12914.85, 12916.8, 12916.9, 12919.45, 12919.9,
    12919.3, 12920.95, 12922.0, 12923.65, 12925.1, 12924.95, 12926.4, 12927.45, 12928.2, 12929.1,
    12931.15, 12931.45, 12933.5, 12932.9, 12934.3, 12936.95, 12935.35, 12937.0, 12939.4, 12940.15,
    12941.2, 12942.8, 12942.9, 12942.5, 12944.75, 12945.65, 12947.0, 12946.85, 12948.3, 12949.85,
    12950.25, 12949.8, 12950.7, 12955.0, 12954.45, 12953.85, 12957.0, 12957.3, 12957.9, 12958.55,
    12960.85, 12962.05, 12962.1, 12962.35, 12963.1, 12963.85, 12965.45, 12968.45, 12968.1, 12969.15,
    12970.15, 12972.0, 12970.75, 12972.4, 12975.4, 12975.25, 12976.25, 12976.95, 12979.0, 12979.25,
    12981.0, 12981.2, 12981.95, 12983.45, 12983.65, 12984.15, 12987.45, 12988.45, 12987.45, 12989.6,
    12990.45, 12990.9, 12992.45, 12993.65, 12994.8, 12995.4, 12997.6, 12996.25, 12998.45, 12999.8,
]


class Trader:
    def bid(self):
        return 15

    def run(self, state: TradingState):
        memory = self._load_state(state.traderData)
        result: Dict[str, List[Order]] = {}

        for product, order_depth in state.order_depths.items():
            position = state.position.get(product, 0)
            best_bid, best_bid_volume = self._best_bid(order_depth)
            best_ask, best_ask_volume = self._best_ask(order_depth)

            if best_bid is None or best_ask is None:
                result[product] = []
                continue

            mid = 0.5 * (best_bid + best_ask)
            micro = self._microprice(best_bid, best_bid_volume, best_ask, best_ask_volume)

            if product == "ASH_COATED_OSMIUM":
                fair, state_metrics = self._update_osmium_state(memory, mid, micro)
                orders = self._trade_osmium(order_depth, position, fair, state_metrics)
            elif product == "INTARIAN_PEPPER_ROOT":
                fair, state_metrics = self._update_pepper_state(memory, state.timestamp, mid, micro)
                orders = self._trade_pepper(order_depth, position, fair, state_metrics)
            else:
                orders = []

            result[product] = orders

        return result, 0, self._dump_state(memory)

    def _trade_osmium(
        self,
        order_depth: OrderDepth,
        position: int,
        fair: float,
        state_metrics: Dict[str, float],
    ) -> List[Order]:
        orders: List[Order] = []
        limit = POSITION_LIMITS["ASH_COATED_OSMIUM"]
        buy_capacity = limit - position
        sell_capacity = limit + position

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders

        spread = best_ask - best_bid
        zscore = state_metrics["zscore"]
        micro_gap = state_metrics["micro_gap"]
        ret1 = state_metrics["ret1"]
        buy_edge = 2.5
        sell_edge = 2.5
        if spread >= 17:
            buy_edge -= 0.5
            sell_edge -= 0.5
        if position > 22:
            buy_edge += 1.0
        elif position < -22:
            sell_edge += 1.0
        # Favor passive monetization unless the book is clearly cheap/rich.
        buy_edge += 0.5
        sell_edge += 0.5

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", bid_price, -quantity))
                    sell_capacity -= quantity

        inventory_skew = 0.24 if abs(position) <= 20 else 0.38
        reservation = fair - inventory_skew * position
        quote_gap = 1 if spread >= 15 else 2
        if zscore <= -1.5 or micro_gap >= 1.0 or ret1 < 0:
            reservation += 0.8
        elif zscore >= 1.5 or micro_gap <= -1.0 or ret1 > 0:
            reservation -= 0.8

        buy_quote = min(int(math.floor(reservation - quote_gap)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + quote_gap)), best_ask - 1)

        if buy_quote < sell_quote:
            buy_size = 28 if spread >= 15 else 18
            sell_size = 28 if spread >= 15 else 18
            favored_buy = zscore <= -1.25 or micro_gap >= 1.0 or ret1 < 0
            favored_sell = zscore >= 1.25 or micro_gap <= -1.0 or ret1 > 0
            if zscore <= -1.25:
                buy_size += 4
                sell_size = max(0, sell_size - 3)
            elif zscore >= 1.25:
                sell_size += 4
                buy_size = max(0, buy_size - 3)
            if position > 16:
                buy_size = max(0, buy_size - 6)
                sell_size += 3
            elif position < -16:
                sell_size = max(0, sell_size - 6)
                buy_size += 3

            primary_buy = buy_size
            reload_buy = 0
            primary_sell = sell_size
            reload_sell = 0

            if spread >= 17:
                reload_buy = 8 if favored_buy else 5
                reload_sell = 8 if favored_sell else 5
                primary_buy += 6 if favored_buy else 2
                primary_sell += 6 if favored_sell else 2

            if position < 64 and primary_buy > 0:
                quantity = min(primary_buy, buy_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", buy_quote, quantity))
                    buy_capacity -= quantity
            if (
                position < 64
                and reload_buy > 0
                and spread >= 17
                and buy_quote + 1 < sell_quote
            ):
                quantity = min(reload_buy, buy_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", buy_quote - 1, quantity))
                    buy_capacity -= quantity

            if position > -64 and primary_sell > 0:
                quantity = min(primary_sell, sell_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", sell_quote, -quantity))
                    sell_capacity -= quantity
            if (
                position > -64
                and reload_sell > 0
                and spread >= 17
                and sell_quote - 1 > buy_quote
            ):
                quantity = min(reload_sell, sell_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", sell_quote + 1, -quantity))
                    sell_capacity -= quantity

        return orders

    def _trade_pepper(
        self,
        order_depth: OrderDepth,
        position: int,
        fair: float,
        state_metrics: Dict[str, float],
    ) -> List[Order]:
        orders: List[Order] = []
        limit = POSITION_LIMITS["INTARIAN_PEPPER_ROOT"]
        buy_capacity = limit - position
        sell_capacity = limit + position

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders

        spread = best_ask - best_bid
        deviation = fair - state_metrics["mid"]
        micro_gap = state_metrics["micro_gap"]
        ret1 = state_metrics["ret1"]
        offset_error = state_metrics["offset_error"]

        core_target = self._pepper_core_target(state_metrics["mid"], fair)
        max_target = min(limit, core_target + 8)

        # Pepper is structurally trending upward through the day.
        # Build and keep a large core long, then market-make around that base.
        core_buy_need = max(0, min(buy_capacity, core_target - position))
        if core_buy_need > 0:
            urgency_premium = 8.0 if position < core_target * 0.5 else 6.0
            if deviation >= 1.5:
                urgency_premium += 1.0
            for ask_price in sorted(order_depth.sell_orders):
                ask_volume = -order_depth.sell_orders[ask_price]
                if ask_price <= fair + urgency_premium:
                    quantity = min(ask_volume, buy_capacity, core_buy_need)
                    if quantity > 0:
                        orders.append(Order("INTARIAN_PEPPER_ROOT", ask_price, quantity))
                        buy_capacity -= quantity
                        core_buy_need -= quantity
                if core_buy_need <= 0 or buy_capacity <= 0:
                    break

        buy_edge = 0.5
        sell_edge = 0.5
        if spread >= 14:
            buy_edge -= 0.25
            sell_edge -= 0.25
        if position > core_target + 10:
            buy_edge += 1.0
        elif position < core_target - 30:
            sell_edge += 1.0

        soft_floor = max(0, core_target - 8)
        sell_trade_capacity = max(0, position - soft_floor)

        if position > core_target + 14 and best_bid >= fair - 1:
            reduce_qty = min(sell_trade_capacity, max(8, min(24, position - core_target)))
            if reduce_qty > 0:
                orders.append(Order("INTARIAN_PEPPER_ROOT", best_bid, -reduce_qty))
                sell_capacity -= reduce_qty
                sell_trade_capacity -= reduce_qty
        elif position < core_target - 20 and best_ask <= fair + 2:
            reduce_qty = min(buy_capacity, max(8, min(24, core_target - position)))
            if reduce_qty > 0:
                orders.append(Order("INTARIAN_PEPPER_ROOT", best_ask, reduce_qty))
                buy_capacity -= reduce_qty

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge and position < max_target:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge:
                quantity = min(bid_volume, sell_trade_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", bid_price, -quantity))
                    sell_capacity -= quantity
                    sell_trade_capacity -= quantity

        residual_position = position - core_target
        inventory_skew = 0.06 if abs(residual_position) <= 16 else 0.12
        reservation = fair - inventory_skew * residual_position
        reservation += 0.55 * micro_gap
        reservation -= 0.15 * ret1
        if deviation >= 1.5:
            reservation += 0.8
        elif deviation <= -1.5:
            reservation -= 0.8

        buy_quote = best_bid + 1 if reservation >= best_bid + 1 else int(math.floor(reservation))
        sell_quote = best_ask - 1 if reservation <= best_ask - 1 else int(math.ceil(reservation))
        buy_quote = min(buy_quote, best_ask - 1)
        sell_quote = max(sell_quote, best_bid + 1)

        if buy_quote < sell_quote:
            buy_size = 54 if spread >= 13 else 34
            sell_size = 38 if spread >= 13 else 24
            if deviation >= 1.5:
                buy_size += 12
                sell_size = max(0, sell_size - 6)
            elif deviation <= -1.5:
                sell_size += 12
                buy_size = max(0, buy_size - 6)
            if offset_error > 1.0:
                buy_size += 6
                sell_size = max(0, sell_size - 2)
            elif offset_error < -1.0:
                sell_size += 6
                buy_size = max(0, buy_size - 2)
            if position > core_target + 12:
                buy_size = max(0, buy_size - 14)
                sell_size += 8
            elif position < core_target - 20:
                sell_size = max(0, sell_size - 14)
                buy_size += 8

            if position < max_target and buy_size > 0:
                quantity = min(buy_size, buy_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", buy_quote, quantity))
                    buy_capacity -= quantity
            if position > soft_floor and sell_size > 0:
                quantity = min(sell_size, sell_trade_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", sell_quote, -quantity))
                    sell_capacity -= quantity
                    sell_trade_capacity -= quantity

        return orders

    def _update_osmium_state(self, memory: Dict[str, float], mid: float, micro: float):
        previous_mid = float(memory.get("osmium_prev_mid", mid))
        previous_slow = float(memory.get("osmium_slow_ema", OSMIUM_ANCHOR))
        previous_abs_dev = float(memory.get("osmium_abs_dev", 4.0))

        micro_gap = micro - mid
        ret1 = mid - previous_mid
        slow_ema = previous_slow + 0.10 * (mid - previous_slow)
        abs_dev = previous_abs_dev + 0.10 * (abs(mid - slow_ema) - previous_abs_dev)
        denom = max(2.0, abs_dev * 1.6)
        zscore = (mid - slow_ema) / denom

        fair = (
            0.55 * OSMIUM_ANCHOR
            + 0.45 * slow_ema
            + 0.90 * micro_gap
            - 0.65 * ret1
            - 0.90 * zscore
        )
        memory["osmium_prev_mid"] = mid
        memory["osmium_slow_ema"] = slow_ema
        memory["osmium_abs_dev"] = abs_dev

        return fair, {
            "zscore": zscore,
            "micro_gap": micro_gap,
            "ret1": ret1,
        }

    def _update_pepper_state(self, memory: Dict[str, float], timestamp: int, mid: float, micro: float):
        reference = self._pepper_reference(timestamp)
        raw_offset = mid - reference
        previous_offset = float(memory.get("pepper_offset", raw_offset))
        previous_mid = float(memory.get("pepper_prev_mid", mid))

        # Learn the day's small level offset quickly, then mostly trust the reference path.
        alpha = 0.55 if timestamp <= 10000 else 0.05
        offset = previous_offset + alpha * (raw_offset - previous_offset)
        fair = reference + offset
        micro_gap = micro - mid
        ret1 = mid - previous_mid
        offset_error = raw_offset - offset

        adjusted_fair = reference + 0.70 * offset + 0.85 * micro_gap - 0.20 * ret1

        memory["pepper_offset"] = offset
        memory["pepper_prev_mid"] = mid

        return adjusted_fair, {
            "mid": mid,
            "reference": reference,
            "offset": offset,
            "offset_error": offset_error,
            "micro_gap": micro_gap,
            "ret1": ret1,
        }

    def _pepper_reference(self, timestamp: int) -> float:
        bucket_float = max(0.0, min(timestamp / PEPPER_BUCKET, len(PEPPER_DAY0_CURVE) - 1))
        lower = int(bucket_float)
        upper = min(lower + 1, len(PEPPER_DAY0_CURVE) - 1)
        weight = bucket_float - lower
        return PEPPER_DAY0_CURVE[lower] * (1.0 - weight) + PEPPER_DAY0_CURVE[upper] * weight

    def _pepper_core_target(self, mid: float, fair: float) -> int:
        # The path has a strong upward carry with small drawdowns.
        # Hold a structural long and trade around it.
        target = 72
        if fair - mid >= 2.0:
            target = 76
        elif fair - mid <= -2.0:
            target = 64
        return max(56, min(78, target))

    def _best_bid(self, order_depth: OrderDepth):
        if not order_depth.buy_orders:
            return None, 0
        price = max(order_depth.buy_orders)
        return price, order_depth.buy_orders[price]

    def _best_ask(self, order_depth: OrderDepth):
        if not order_depth.sell_orders:
            return None, 0
        price = min(order_depth.sell_orders)
        return price, -order_depth.sell_orders[price]

    def _microprice(self, best_bid: int, best_bid_volume: int, best_ask: int, best_ask_volume: int) -> float:
        total = best_bid_volume + best_ask_volume
        if total <= 0:
            return 0.5 * (best_bid + best_ask)
        return (best_ask * best_bid_volume + best_bid * best_ask_volume) / total

    def _load_state(self, trader_data: str) -> Dict[str, float]:
        if not trader_data:
            return {}
        try:
            payload = json.loads(trader_data)
        except Exception:
            return {}
        return payload if isinstance(payload, dict) else {}

    def _dump_state(self, memory: Dict[str, float]) -> str:
        return json.dumps(memory, separators=(",", ":"))
