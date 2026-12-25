import importlib.util
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "generate-product-post.py"
SPEC = importlib.util.spec_from_file_location("generate_product_post", SCRIPT)
generate_product_post = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generate_product_post)


class ProductPostFilenameTests(unittest.TestCase):
    def test_new_product_post_filename_has_no_date_prefix(self):
        filepath, _ = generate_product_post.build_markdown(
            "Wholesale Wooden Rosary Cross Pendant",
            {"url": "https://example.com/product", "title": "Example product"},
            "## Overview",
            "",
        )
        self.assertEqual(filepath, "content/posts/wholesale-wooden-rosary-cross-pendant.md")

    def test_product_cta_is_data_driven_not_duplicated_in_body(self):
        _, content = generate_product_post.build_markdown(
            "Wholesale Wooden Rosary Cross Pendant",
            {"url": "https://mecrt.com/product/example", "title": "Example product"},
            "## Overview\n\nEditorial body.",
            "",
        )
        self.assertIn('product_url: "https://mecrt.com/product/example"', content)
        self.assertNotIn("View this product on mecrt.com", content)
        self.assertNotIn("Request a Wholesale Quote", content)

    def test_product_title_is_capped_for_search_results(self):
        self.assertEqual(len(generate_product_post.validate_title("x" * 80)), 65)


if __name__ == "__main__":
    unittest.main()
