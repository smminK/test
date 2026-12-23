"""문제 2의 ID 검사 — 문제 2 테스트 파일과, 매핑의 PICKUP이 아닌 행(CATALOG · PRICING · COMMON)."""

from django.test import SimpleTestCase

from catalog.tests.ids import IdChecks


class Problem2IdTest(IdChecks, SimpleTestCase):
    problem = 2

    def owns(self, domain):
        return domain != "PICKUP"
