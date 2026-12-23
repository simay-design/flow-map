import unittest
from pathlib import Path

from flowmap import parse, render

SMALL = "# Main\n## page home | Home\n  section Top\n    button Start | to=done\n## page done | Done\n"


class FlowMap(unittest.TestCase):
    def test_reads_levels_and_links(self):
        data, mistakes = parse(SMALL)
        self.assertEqual(mistakes, [])
        self.assertEqual(data["nodes"]["home"]["kids"], ["home-1"])
        self.assertEqual(data["nodes"]["home-2"]["p"], "home-1")
        self.assertEqual(data["nodes"]["home-2"]["to"], ["done"])

    def test_reports_every_mistake_at_once_with_its_line(self):
        _, mistakes = parse("# Main\n## page home | Home\n  buton Start | to=hme\n   link Odd\n## page home | Again\n")
        self.assertEqual(len(mistakes), 4)
        self.assertIn('line 3: "buton" is not a kind. Did you mean "button"?', mistakes)
        self.assertIn('line 3: to=hme leads nowhere. Did you mean "home"?', mistakes)
        self.assertTrue(any(mistake.startswith("line 4: indent") for mistake in mistakes))
        self.assertTrue(any("already used on line 2" in mistake for mistake in mistakes))

    def test_never_crashes_on_broken_files(self):
        for text in ("", "hello", "## page", "## page a", "  button X", "# A\n  button X", "# A\n## page a | A\n\tlink x"):
            self.assertTrue(parse(text)[1], text)

    def test_a_name_cannot_break_out_of_the_page(self):
        data, _ = parse("title: <b>x\n# M\n## page a | </script><script>alert(1)</script>\n")
        page = render(data)
        self.assertNotIn("<script>alert", page)
        self.assertIn("&lt;b&gt;x", page)

    def test_the_examples_have_no_mistakes(self):
        for example in Path(__file__).parent.glob("examples/*.txt"):
            self.assertEqual(parse(example.read_text(encoding="utf-8"))[1], [], example)


if __name__ == "__main__":
    unittest.main()
