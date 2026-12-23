"""회원가와 할인율 계산. 모든 화면이 이 모듈을 거친다."""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%). 할인율 설정을 읽는 유일한 곳이다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다."""
    if tier == "basic":
        return price  # 일반 등급은 정가 그대로(버림 없음)
    discounted = price * (100 - discount_rate(tier)) // 100
    return discounted - discounted % 10  # 10원 미만 버림
