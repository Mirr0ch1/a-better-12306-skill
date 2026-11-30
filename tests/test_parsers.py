import sys
import unittest
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import rail  # noqa: E402


def make_row(**overrides: str) -> str:
    fields = [""] * 59
    fields[2] = "240000G100"
    fields[3] = "G1"
    fields[6] = "VNP"
    fields[7] = "AOH"
    fields[8] = "06:30"
    fields[9] = "11:24"
    fields[10] = "04:54"
    fields[11] = "Y"
    fields[23] = "有"   # 软卧 / 一等卧
    fields[29] = "有"   # 硬座
    fields[30] = "有"   # 二等座
    fields[32] = "20"   # 商务座
    fields[34] = "9MO"
    fields[37] = "1"    # 支持候补
    fields[39] = "9199500020M092900021O055300021O055303088"
    fields[46] = "5#1#Q03#0#z#0#z#z#102"
    for key, value in overrides.items():
        fields[int(key)] = value
    return "|".join(fields)


class DecodeFlagsTest(unittest.TestCase):
    def test_full_flag_set(self) -> None:
        flags = rail.decode_dw_flag("5#1#Q0304#0#z#0#z#9MOW#102")
        self.assertEqual(
            flags,
            ["智能动车组", "复兴号", "静音车厢", "老年优惠"],
        )

    def test_plain_train(self) -> None:
        self.assertEqual(rail.decode_dw_flag("0#0#0#0#z#0#43#z#202"), ["支持选铺"])
        self.assertEqual(rail.decode_dw_flag(""), [])


class PriceParseTest(unittest.TestCase):
    def test_new_price_string(self) -> None:
        prices = rail.parse_prices("9199500020M092900021O055300021O055303088")
        self.assertEqual(prices["A9"], "¥1995.0")
        self.assertEqual(prices["M"], "¥929.0")
        self.assertEqual(prices["O"], "¥553.0")
        self.assertEqual(prices["WZ"], "¥553.0")


class ParseTrainTest(unittest.TestCase):
    def test_seats_and_models(self) -> None:
        train = rail.parse_train(make_row(), {"VNP": "北京南", "AOH": "上海虹桥"})
        self.assertIsNotNone(train)
        assert train is not None
        self.assertEqual(train["train_code"], "G1")
        self.assertEqual(train["from_station"], "北京南")
        self.assertEqual(train["to_station"], "上海虹桥")
        self.assertEqual(train["seats"]["swz"], "20")
        self.assertEqual(train["seats"]["yz"], "有")
        self.assertEqual(train["seats"]["dw"], "--")
        self.assertTrue(train["can_web_buy"])
        self.assertTrue(train["houbu"])
        self.assertIn("复兴号", train["models"])
        self.assertEqual(train["prices"]["M"], "¥929.0")

    def test_short_row_is_ignored(self) -> None:
        self.assertIsNone(rail.parse_train("a|b|c", {}))


class FiltersTest(unittest.TestCase):
    def test_model_and_seat_all_match(self) -> None:
        train = rail.parse_train(make_row(), {"VNP": "北京南", "AOH": "上海虹桥"})
        assert train is not None
        kept = rail.apply_filters(
            [train],
            types="G",
            seats={"yz"},
            models={"复兴号"},
            depart=rail.parse_time_range("06:00-12:00"),
            arrive=None,
            max_duration=rail.parse_duration("5h"),
            available_only=True,
        )
        self.assertEqual(len(kept), 1)

        dropped = rail.apply_filters(
            [train],
            types="D",
            seats=set(),
            models=set(),
            depart=None,
            arrive=None,
            max_duration=None,
            available_only=False,
        )
        self.assertEqual(dropped, [])


class DateTest(unittest.TestCase):
    def test_relative_date(self) -> None:
        expected = (rail.today() + timedelta(days=1)).isoformat()
        self.assertEqual(rail.normalize_date("明天"), expected)

    def test_bad_date(self) -> None:
        with self.assertRaises(rail.RailError):
            rail.normalize_date("not-a-date")


if __name__ == "__main__":
    unittest.main()
