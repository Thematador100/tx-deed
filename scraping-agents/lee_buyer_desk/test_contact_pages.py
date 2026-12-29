import unittest
from scrapy.http import HtmlResponse
from contact_pages import extract, public_url


class TestExtraction(unittest.TestCase):
    def test_channels(self):
        html = """<body><a href="mailto:first@example.test?subject=hello">Contact</a>
            <a href="tel:+12025550113;ext=82">Office</a>
            <p>Other contact (202) 555-0114 · alternate@example.test</p>
            <script type="application/ld+json">{"telephone":["+442079460123","+12025550116"]}</script>
            <script>let a="wrong@example.test"</script></body>"""
        result = extract(HtmlResponse('https://example.test/',body=html,encoding='utf8'),
                         {'Reference':'I001','Source':'https://example.test/'})
        self.assertEqual({r['value'] for r in result['routes']},
                         {'first@example.test','+12025550113;ext=82','(202) 555-0114',
                          'alternate@example.test','+442079460123','+12025550116'})
        self.assertEqual(result['Reference'],'I001')

    def test_check_url(self):
        for bad in ['file:///info','http://127.0.0.1','https://localhost','https://user:pass@example.test/']:
            with self.assertRaises(ValueError):
                public_url(bad)


if __name__=='__main__':
    unittest.main()
