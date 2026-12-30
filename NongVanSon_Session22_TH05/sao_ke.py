"""Sao kê tài khoản BIDV theo ngày: sổ giao dịch luôn xếp theo ngày; tra khoảng ngày bằng bisect; đo so với cách duyệt cả sổ."""
from bisect import bisect_left, bisect_right
import random
import timeit


def make_rows():
    """Có sẵn. Dữ liệu mẫu: list (ngày, mã, số tiền, nội dung) xếp theo ngày; cùng ngày theo thứ tự phát sinh."""
    return [("2026-12-01", "GD0001", 15000000, "Nhận lương"), ("2026-12-01", "GD0002", -350000, "Thanh toán điện"),
            ("2026-12-03", "GD0003", -1200000, "Chuyển khoản"), ("2026-12-05", "GD0004", -89000, "Mua sắm online"),
            ("2026-12-05", "GD0005", 2000000, "Nhận chuyển khoản"), ("2026-12-05", "GD0006", -45000, "Cà phê"),
            ("2026-12-08", "GD0007", -5000000, "Gửi tiết kiệm"), ("2026-12-10", "GD0008", -150000, "Nạp điện thoại")]


def money(value):
    """Có sẵn. -350000 -> "-350.000đ"."""
    return "{:,}".format(value).replace(",", ".") + "đ"


def check_date(text):
    """Có sẵn. Ngày dạng YYYY-MM-DD (tháng 01-12, ngày 01-31); trả chuỗi đã bỏ khoảng trắng."""
    t = text.strip()
    p = t.split("-")
    if len(t) != 10 or len(p) != 3 or not all(x.isdigit() for x in p) or len(p[0]) != 4 \
            or not 1 <= int(p[1]) <= 12 or not 1 <= int(p[2]) <= 31:
        raise ValueError("Ngày phải có dạng YYYY-MM-DD")
    return t


def period_scan(rows, start, end):
    """Có sẵn. Bản cũ: duyệt cả sổ, trả các giao dịch có start <= ngày <= end."""
    return [r for r in rows if start <= r[0] <= end]


class Statement:
    """Sổ giao dịch luôn xếp theo ngày; dates là list ngày song song với rows (dates[i] == rows[i][0])."""

    def __init__(self, rows=()):
        self.rows = list(rows)
        self.dates = [r[0] for r in self.rows]
        self.next_no = len(self.rows) + 1

    def add(self, date_text, amount_text, note):
        """Thêm giao dịch; cùng ngày thì đứng sau các giao dịch đã có của ngày đó. Trả (mã mới, vị trí đã chèn)."""
        # Kiểm tra theo thứ tự ngày, số tiền, nội dung; lỗi thì chưa đổi gì và chưa tăng số mã
        date = check_date(date_text)
        amount_text = amount_text.strip()
        digits = amount_text[1:] if amount_text[:1] in ("+", "-") else amount_text
        if not (digits.isascii() and digits.isdigit()) or not 0 < abs(int(amount_text)) <= 500000000:
            raise ValueError("Số tiền phải là số nguyên khác 0, từ -500000000 đến 500000000")
        note = note.strip()
        if not 1 <= len(note) <= 30:
            raise ValueError("Nội dung phải có từ 1 đến 30 ký tự")
        # bisect_right: chèn SAU mọi giao dịch cùng ngày (giữ thứ tự phát sinh)
        position = bisect_right(self.dates, date)
        code = "GD%04d" % self.next_no
        self.next_no += 1
        # Chèn cùng vị trí vào cả hai list để rows và dates luôn khớp nhau
        self.rows.insert(position, (date, code, int(amount_text), note))
        self.dates.insert(position, date)
        return code, position

    def bounds(self, start_text, end_text):
        """Trả (vị trí đầu, vị trí sau cuối) của khoảng ngày [start, end] (gồm cả hai đầu). Dùng bisect, không vòng lặp."""
        start = check_date(start_text)
        end = check_date(end_text)
        if start > end:
            raise ValueError("Khoảng ngày không hợp lệ: %s - %s" % (start, end))
        # Ngày đầu: bisect_left đứng TRƯỚC các giao dịch cùng ngày nên lấy được cả ngày đầu.
        # Ngày cuối: bisect_right đứng SAU các giao dịch cùng ngày nên lấy được cả ngày cuối
        return bisect_left(self.dates, start), bisect_right(self.dates, end)

    def period(self, start_text, end_text):
        """Các giao dịch trong khoảng ngày (list MỚI)."""
        first, after_last = self.bounds(start_text, end_text)
        return self.rows[first:after_last]  # lát cắt luôn là list mới

    def summary(self, start_text, end_text):
        """Trả (số giao dịch, tổng tiền vào, tổng tiền ra) trong khoảng ngày; tiền ra là số âm."""
        income = 0
        outcome = 0
        found = self.period(start_text, end_text)
        for _, _, amount, _ in found:
            if amount > 0:
                income += amount
            else:
                outcome += amount
        return len(found), income, outcome


def fake_rows(rng, count):
    """Có sẵn. Sổ giả: count giao dịch trong năm 2026, xếp theo ngày."""
    days = sorted("2026-%02d-%02d" % (rng.randint(1, 12), rng.randint(1, 28)) for _ in range(count))
    return [(d, "GD%06d" % k, rng.choice((-1, 1)) * rng.randint(1, 500) * 1000, "x") for k, d in enumerate(days)]


def benchmark(sizes=(20000, 40000, 80000), queries=200):
    """Mỗi n một dòng (n, ms duyệt cả sổ, ms bisect) cho cùng queries khoảng ngày ngẫu nhiên; hạt giống 20."""
    table = []
    for n in sizes:
        # Dựng sổ và các khoảng ngày NGOÀI phần tính giờ; hai cách dùng cùng một dữ liệu
        rng = random.Random(20)
        rows = fake_rows(rng, n)
        statement = Statement(rows)
        pairs = []
        for _ in range(queries):
            first = "2026-%02d-%02d" % (rng.randint(1, 12), rng.randint(1, 28))
            second = "2026-%02d-%02d" % (rng.randint(1, 12), rng.randint(1, 28))
            pairs.append((min(first, second), max(first, second)))
        scan_ms = timeit.timeit(lambda: [period_scan(rows, x, y) for x, y in pairs], number=1) * 1000
        bisect_ms = timeit.timeit(lambda: [statement.bounds(x, y) for x, y in pairs], number=1) * 1000
        table.append((n, round(scan_ms, 1), round(bisect_ms, 2)))
    return table
