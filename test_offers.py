import json
import os
import urllib.error
import unittest
from unittest.mock import patch
from urllib.request import Request

from offers import (
    OfferLookupError,
    _MarketplaceRedirectHandler,
    _extract_featured_product_data,
    build_offer,
    extract_item_id,
    format_currency,
    generate_marketing_phrase,
    get_offer,
)


class OfferTests(unittest.TestCase):
    def test_extracts_listing_id_from_standard_product_url(self):
        self.assertEqual(
            extract_item_id("https://produto.mercadolivre.com.br/MLB-1234567890-item"),
            "MLB1234567890",
        )

    def test_rejects_non_marketplace_hosts(self):
        with self.assertRaisesRegex(ValueError, "Use um link"):
            extract_item_id("https://example.com/MLB1234567890")

    def test_rejects_url_with_too_short_item_code(self):
        with self.assertRaisesRegex(ValueError, "código MLB"):
            extract_item_id("https://www.mercadolivre.com.br/p/MLB12345")

    @patch("offers._resolve_short_link", return_value="https://produto.mercadolivre.com.br/MLB-1234567890-item")
    def test_extracts_id_from_mercado_livre_short_link(self, resolve_short_link):
        self.assertEqual(extract_item_id("https://meli.la/1rghUou"), "MLB1234567890")
        resolve_short_link.assert_called_once_with("https://meli.la/1rghUou")

    @patch("offers._resolve_short_link", return_value="https://www.mercadolivre.com.br/social/example")
    @patch("offers._fetch_featured_product", return_value={"id": "MLB1234567890"})
    def test_extracts_featured_item_id_from_affiliate_profile(self, fetch_featured, resolve_short_link):
        self.assertEqual(extract_item_id("https://meli.la/1rghUou"), "MLB1234567890")
        fetch_featured.assert_called_once_with("https://www.mercadolivre.com.br/social/example")
        resolve_short_link.assert_called_once()

    def test_extracts_item_id_from_featured_card_data(self):
        page = (
            '<script>{"id":"card-featured","recommendation_data":'
            '{"polycards":[{"unique_id":"abc","metadata":{"id":"MLB1234567890"},'
            '"components":[{"type":"title","id":"title","title":{"text":"Produto em destaque"}},'
            '{"type":"price","id":"price","price":{"previous_price":{"value":100.0,"currency":"BRL"},'
            '"current_price":{"value":79.9,"currency":"BRL"},"discount_pct":20}}]}]}}</script>'
        )
        product = _extract_featured_product_data(page)
        self.assertEqual(product["id"], "MLB1234567890")
        self.assertEqual(product["title"], "Produto em destaque")
        self.assertEqual(product["price"], 79.9)
        self.assertEqual(product["original_price"], 100.0)
        self.assertEqual(product["discount_percent"], 20)

    def test_rejects_profile_without_featured_product(self):
        with self.assertRaisesRegex(ValueError, "produto em destaque"):
            _extract_featured_product_data('<script>{"id":"card-featured","polycards":[]}</script>')

    def test_short_link_redirect_cannot_target_untrusted_host(self):
        handler = _MarketplaceRedirectHandler()
        request = Request("https://meli.la/short")
        with self.assertRaisesRegex(OfferLookupError, "endereço não permitido"):
            handler.redirect_request(
                request,
                None,
                302,
                "Found",
                {},
                "https://127.0.0.1/MLB1234567890",
            )

    def test_formats_brazilian_currency(self):
        self.assertEqual(format_currency("1299.9"), "R$ 1.299,90")

    def test_builds_discount_and_free_shipping_message(self):
        offer = build_offer(
            {
                "title": "Fone Bluetooth",
                "price": 80,
                "original_price": 100,
                "currency_id": "BRL",
                "permalink": "https://produto.mercadolivre.com.br/MLB1234567890",
                "shipping": {"free_shipping": True},
            }
        )
        self.assertEqual(offer["discount_percent"], 20)
        self.assertIn("De: ~R$ 100,00~", offer["text"])
        self.assertIn("*20% OFF*", offer["text"])
        self.assertIn("🚚 Frete grátis", offer["text"])
        self.assertIn("Compre aqui:", offer["text"])

    def test_includes_generated_phrase_in_offer_shape(self):
        offer = build_offer(
            {
                "title": "Fone Bluetooth",
                "price": 80,
                "permalink": "https://produto.mercadolivre.com.br/MLB1234567890",
            },
            marketing_phrase="Mais praticidade para acompanhar o seu dia.",
        )
        self.assertIn("✨ Mais praticidade para acompanhar o seu dia.", offer["text"])

    def test_rejects_incomplete_product_data(self):
        with self.assertRaises(OfferLookupError):
            build_offer({"title": "Produto", "price": 10})

    @patch("offers.urllib.request.urlopen")
    @patch("offers.generate_marketing_phrase", return_value="Mais praticidade para o seu dia.")
    def test_uses_public_item_api_and_adds_ai_phrase(self, generate_phrase, urlopen):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = (
            b'{"title":"Item","price":10,"permalink":"https://ml.example/item"}'
        )
        urlopen.return_value = response
        offer = get_offer("https://produto.mercadolivre.com.br/MLB1234567890-item")
        self.assertEqual(offer["title"], "Item")
        self.assertIn("✨ Mais praticidade para o seu dia.", offer["text"])
        self.assertIn(
            "Compre aqui: https://produto.mercadolivre.com.br/MLB1234567890-item",
            offer["text"],
        )
        generate_phrase.assert_called_once_with("Item")
        self.assertIn("api.mercadolibre.com/items/MLB1234567890", urlopen.call_args.args[0].full_url)

    @patch("offers.urllib.request.urlopen")
    @patch("offers.generate_marketing_phrase", return_value="Um bom achado para a sua rotina.")
    @patch(
        "offers._resolve_item",
        return_value=("MLB1234567890", {"id": "MLB1234567890", "title": "Produto em destaque"}),
    )
    def test_generates_featured_product_offer_with_vitrine_link(self, fetch_featured, generate_phrase, urlopen):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = (
            b'{"title":"Produto em destaque","price":49.9,"permalink":"https://ml.example/item"}'
        )
        urlopen.return_value = response
        vitrine_url = "https://www.mercadolivre.com.br/social/example?ref=affiliate"

        offer = get_offer(vitrine_url)

        self.assertEqual(offer["title"], "Produto em destaque")
        self.assertIn(f"Compre aqui: {vitrine_url}", offer["text"])
        self.assertNotIn("ml.example", offer["text"])
        fetch_featured.assert_called_once()
        generate_phrase.assert_called_once_with("Produto em destaque")

    @patch("offers.urllib.request.urlopen")
    @patch("offers.generate_marketing_phrase", return_value="Um bom achado para a sua rotina.")
    @patch(
        "offers._resolve_item",
        return_value=(
            "MLB1234567890",
            {
                "id": "MLB1234567890",
                "title": "Kit em destaque",
                "price": 99.99,
                "original_price": 159.99,
                "discount_percent": 37,
                "currency_id": "BRL",
            },
        ),
    )
    def test_uses_featured_card_data_when_item_api_forbids_request(
        self, resolve_item, generate_phrase, urlopen
    ):
        urlopen.side_effect = urllib.error.HTTPError(
            "https://api.mercadolibre.com/items/MLB1234567890",
            403,
            "Forbidden",
            {},
            None,
        )
        vitrine_url = "https://www.mercadolivre.com.br/social/example?ref=affiliate"

        offer = get_offer(vitrine_url)

        self.assertEqual(offer["title"], "Kit em destaque")
        self.assertEqual(offer["price"], "R$ 99,99")
        self.assertEqual(offer["discount_percent"], 37)
        self.assertIn("*37% OFF*", offer["text"])
        self.assertIn(f"Compre aqui: {vitrine_url}", offer["text"])
        generate_phrase.assert_called_once_with("Kit em destaque")

    @patch.dict(os.environ, {}, clear=True)
    def test_generates_product_relevant_phrase_without_api_key(self):
        phrase = generate_marketing_phrase("Fone Bluetooth")
        self.assertIn(
            phrase,
            {
                "Mais tecnologia para acompanhar o seu dia a dia.",
                "Um upgrade na rotina pode começar com uma boa escolha.",
                "Tecnologia que combina com os seus melhores momentos.",
                "Dê mais espaço para praticidade na sua rotina.",
                "Um achado para quem gosta de tecnologia no dia a dia.",
            },
        )

    @patch.dict(os.environ, {}, clear=True)
    def test_avoids_repeating_the_last_local_phrase_for_same_category(self):
        with patch("offers.random.choice", side_effect=lambda choices: choices[0]):
            first = generate_marketing_phrase("Fone Bluetooth")
            second = generate_marketing_phrase("Headphone sem fio")
        self.assertNotEqual(first, second)

    @patch.dict(os.environ, {}, clear=True)
    def test_generates_pet_relevant_phrase(self):
        phrase = generate_marketing_phrase("Racao para cachorro adulto")
        self.assertIn(
            phrase,
            {
                "Mais cuidado para quem faz parte da familia.",
                "Pequenas escolhas deixam a rotina do seu pet melhor.",
                "Uma opção pensada para os momentos com seu companheiro.",
                "Mais conforto e bem-estar para o seu pet.",
                "Cuide de quem te espera todos os dias.",
            },
        )

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True)
    @patch("offers.urllib.request.urlopen")
    def test_generates_phrase_with_openai_responses_api(self, urlopen):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {
                "output": [
                    {
                        "type": "message",
                        "content": [
                            {
                                "type": "output_text",
                                "text": "Mais praticidade para acompanhar o seu dia.",
                            }
                        ],
                    }
                ]
            }
        ).encode("utf-8")
        urlopen.return_value = response

        phrase = generate_marketing_phrase("Fone Bluetooth")

        self.assertEqual(phrase, "Mais praticidade para acompanhar o seu dia.")
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.openai.com/v1/responses")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
        self.assertIn("Fone Bluetooth", json.loads(request.data)["input"])


if __name__ == "__main__":
    unittest.main()
