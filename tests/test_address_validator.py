import unittest

from src.exceptions import InputException, PluginErrorCode
from src.validator import parse_server_address, format_address

# 基础合规的地址
GOOD_ADDRESS = [
    "127.0.0.1",
    "127.0.0.1:25565",
    "[2001:db8::1]",
    "[2001:db8::1]:25565",
    "[::1]:25565",
    "localhost",
    "localhost:25565",
    "mc.jemss.example.com",
    "mc.jemss.example.com:25565",
    "jemss.example.com:1",  # 端口边界
    "jemss.example.com:65535",
    "123.com",
    "mc.中文.中国",
    "mc.中文.中国:25565",
    "münchen.de",
    "faß.de",  # IDNA2003 与 IDNA2008 结果有不同
    " a.com:25565\n",  # 这里因为在域名处理时有 strip ，所以是可以接受的
    "jemss.example.com:080",  # 前导零按道理来说应该回规范化的 80 端口
    "[FE80::1%eth0]:25565",  # zone id
    "Play.Example.Com:25565",  # 奇怪的大小写
    "dead.beef",  # 看起来像十六进制
]

EXPECTED_PARSED_GOOD_ADDRESS = [
    ("127.0.0.1", None),
    ("127.0.0.1", 25565),
    ("2001:db8::1", None),
    ("2001:db8::1", 25565),
    ("::1", 25565),
    ("localhost", None),
    ("localhost", 25565),
    ("mc.jemss.example.com", None),
    ("mc.jemss.example.com", 25565),
    ("jemss.example.com", 1),
    ("jemss.example.com", 65535),
    ("123.com", None),
    ("mc.xn--fiq228c.xn--fiqs8s", None),  # 返回处理后的国际化域名
    ("mc.xn--fiq228c.xn--fiqs8s", 25565),
    ("xn--mnchen-3ya.de", None),
    ("xn--fa-hia.de", None),
    ("a.com", 25565),  # 应该返回规范后的无控制符与空格的地址
    ("jemss.example.com", 80),  # 应该回规范化的 80 端口
    ("FE80::1%eth0", 25565),  # zone id 不应该被 lower 掉
    ("play.example.com", 25565),
    ("dead.beef", None),
]

# 不合规的端口号
ADDRESS_TO_TEST_PORTS = [
    "jemss.example.com:65536",  # 测试端口号大小范围限制
    "jemss.example.com:0",
    "jemss.example.com:20266202",
    "jemss.example.com:１２３",  # Unicode 中奇奇怪怪的数字
    "a.com:",  # 只有冒号
    "b.net:+-1",  # 带有奇奇怪怪符号和字母
    "c.net:?1",
    "d.net:123abc",
    "jemss.example.com: 25565",  # 冒号后有空格
]

# 不合规的 IPv6 地址
ADDRESS_TO_TEST_IPV6 = [
    "2001:db8::1",  # 裸IPv6有歧义
    "::1:25565",
    "[::1",  # 缺胳膊少腿的
    "::1]",
    "[::1]123x",  # 括号外还有东西
    "[::1]:",  # 空端口
    "[]",  # 什么都木有
    "[::1]:25565:80",  # 给的实在是太多了
]

# IP 伪装
# 这里要注意 Linux 的地址解析与 Windows 的地址解析有所不同
ADDRESS_TO_TEST_IP_OBFUSCATION = [
    "127.1",
    "127.1:25565",
    "0x7f.1",
    "2130706433",
    "0177.0.0.1",  # 八进制
    "010.1.1.1",  # 八进制
    "0xffffffff",
    "192.168.1",
    "1",
    "127.0.0.1.0",
]

# IDN 国际化域名
ADDRESS_TO_TEST_IDN = [
    "a。b",  # 防止其他句号被自动折叠成 label 分隔符
    "a．b",
    "a｡b",
    "ａｂｃ.com",  # 全角拉丁字母应拒绝
]

# URL 与自然语言残留
ADDRESS_TO_TEST_URL_LIKE_INPUT = [
    "https://example.com",  # 带协议
    "http://example.com:25565",
    "minecraft://example.com",
    "user@example.com",  # userinfo
    "a.com/status",  # 路径
    "a.net?x=1",  # query
    "a.org#frag",  # fragment
    "服务器 example.org",  # 自然语言前缀
]

# 不合规与不可见字符
ADDRESS_TO_TEST_CHARACTERS = [
    "a.com：25565",  # 中文标点
    "a.com、25565",
    "a.com\u00a025565",  # NBSP
    "a.com　25565",  # U+3000 全角空格
    "a.com\u200b25565",  # ZWSP 零宽空格
    "a.com\ufeff25565",  # BOM
    "a.com\u20102556",  # 异体连字符
    "a.com－25565",  # 全角连字符
    "play example.com",  # 内部空白
    "play\n.example.com",  # 内部换行
    "a.com\t25565",  # 内部tab
]

# 错误的结构
ADDRESS_TO_TEST_STRUCTURE = [
    "",
    ".",
    "a..b",
    ".a",
    "a.",  # 这是有意选择的拦截
    "example.com.",
    ":25565",
    "jemss.example.com:25565:80",
]

# SRV
# 这里是有意拦截 SRV 地址
ADDRESS_TO_TEST_SRV = [
    "_minecraft._tcp.example.com",  # 直接输入 SRV 名字是预期外行为
    "_server.example.com",
    "_minecraft._tcp.中文.中国",
]

# 以下是 format 的测试数据
PARSED_HOST_AND_PORT = [
    ("127.0.0.1", None),
    ("127.0.0.1", 25565),
    ("localhost", None),
    ("localhost", 25565),
    # IPv6 需要加方括号
    ("2001:db8::1", None),
    ("2001:db8::1", 25565),
    ("::1", None),
    ("::1", 25565),
    ("::", 25565),
]

EXPECTED_FORMATTED_ADDRESS = [
    "127.0.0.1",
    "127.0.0.1:25565",
    "localhost",
    "localhost:25565",
    "[2001:db8::1]",
    "[2001:db8::1]:25565",
    "[::1]",
    "[::1]:25565",
    "[::]:25565",
]


class TestAddressValidator(unittest.TestCase):
    def test_accept_good_address(self):
        for raw, expected in zip(
            GOOD_ADDRESS, EXPECTED_PARSED_GOOD_ADDRESS, strict=True
        ):
            with self.subTest(address=raw):
                self.assertEqual(parse_server_address(raw), expected)

    def test_reject_bad_port(self):
        for raw in ADDRESS_TO_TEST_PORTS:
            with self.subTest(address=raw):
                with self.assertRaises(InputException) as ctx:
                    parse_server_address(raw)
                self.assertEqual(
                    ctx.exception.code, PluginErrorCode.INP_INVALID_SERVER_ADDRESS
                )

    def test_reject_bad_ipv6(self):
        for raw in ADDRESS_TO_TEST_IPV6:
            with self.subTest(address=raw):
                with self.assertRaises(InputException) as ctx:
                    parse_server_address(raw)
                self.assertEqual(
                    ctx.exception.code, PluginErrorCode.INP_INVALID_SERVER_ADDRESS
                )

    def test_reject_url_like_input(self):
        for raw in ADDRESS_TO_TEST_URL_LIKE_INPUT:
            with self.subTest(address=raw):
                with self.assertRaises(InputException) as ctx:
                    parse_server_address(raw)
                self.assertEqual(
                    ctx.exception.code, PluginErrorCode.INP_INVALID_SERVER_ADDRESS
                )

    def test_reject_ip_obfuscation(self):
        for raw in ADDRESS_TO_TEST_IP_OBFUSCATION:
            with self.subTest(address=raw):
                with self.assertRaises(InputException) as ctx:
                    parse_server_address(raw)
                self.assertEqual(
                    ctx.exception.code, PluginErrorCode.INP_INVALID_SERVER_ADDRESS
                )

    def test_reject_wrong_idn(self):
        for raw in ADDRESS_TO_TEST_IDN:
            with self.subTest(address=raw):
                with self.assertRaises(InputException) as ctx:
                    parse_server_address(raw)
                self.assertEqual(
                    ctx.exception.code, PluginErrorCode.INP_INVALID_SERVER_ADDRESS
                )

    def test_reject_invisible_chars(self):
        for raw in ADDRESS_TO_TEST_CHARACTERS:
            with self.subTest(address=raw):
                with self.assertRaises(InputException) as ctx:
                    parse_server_address(raw)
                self.assertEqual(
                    ctx.exception.code, PluginErrorCode.INP_INVALID_SERVER_ADDRESS
                )

    def test_reject_bad_structure(self):
        for raw in ADDRESS_TO_TEST_STRUCTURE:
            with self.subTest(address=raw):
                with self.assertRaises(InputException) as ctx:
                    parse_server_address(raw)
                self.assertEqual(
                    ctx.exception.code, PluginErrorCode.INP_INVALID_SERVER_ADDRESS
                )

    def test_reject_srv(self):
        for raw in ADDRESS_TO_TEST_SRV:
            with self.subTest(address=raw):
                with self.assertRaises(InputException) as ctx:
                    parse_server_address(raw)
                self.assertEqual(
                    ctx.exception.code, PluginErrorCode.INP_INVALID_SERVER_ADDRESS
                )


class TestAddressFormat(unittest.TestCase):
    def test_format_address(self):
        for raw, expected in zip(
            PARSED_HOST_AND_PORT, EXPECTED_FORMATTED_ADDRESS, strict=True
        ):
            with self.subTest(address=raw):
                self.assertEqual(format_address(raw[0], raw[1]), expected)
