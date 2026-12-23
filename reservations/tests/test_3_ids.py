"""문제 3의 ID 검사 — 문제 3 테스트 파일과, 매핑의 PICKUP 행."""

from django.test import SimpleTestCase

from catalog.tests.ids import IdChecks


class Problem3IdTest(IdChecks, SimpleTestCase):
    problem = 3

    def owns(self, domain):
        return domain == "PICKUP"
