"""
네이버 스마트스토어 자동 주문 스케줄러 설정
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """설정 클래스"""

    # 네이버 로그인 정보 (환경변수에서 로드)
    NAVER_ID = os.getenv("NAVER_ID", "")
    NAVER_PW = os.getenv("NAVER_PW", "")

    # 마이머랭 스토어 정보
    STORE_NAME = "마이머랭"
    STORE_URL = os.getenv(
        "STORE_URL",
        "https://smartstore.naver.com/mymeringue"  # 예시 URL, 실제 URL로 변경 필요
    )

    # 구매할 상품 URL (찜하기 페이지 또는 상품 직접 링크)
    PRODUCT_URL = os.getenv("PRODUCT_URL", "")

    # 스케줄 설정
    # 매주 금요일 22시 오픈
    SCHEDULE_DAY = "friday"
    SCHEDULE_HOUR = 22
    SCHEDULE_MINUTE = 0

    # 오픈 전 대기 시작 시간 (초 단위, 오픈 59초 전 진입)
    PRE_OPEN_SECONDS = 59

    # 새로고침 간격 (밀리초)
    REFRESH_INTERVAL_MS = 100

    # 최대 재시도 횟수
    MAX_RETRY_COUNT = 30

    # 상품 옵션 설정
    class ProductOptions:
        """상품 옵션 설정"""
        # 수량
        QUANTITY = 1

        # 보냉포장 추가 여부 (1,000원 추가)
        ADD_COLD_PACKAGING = True

        # 6개 세트 구매 여부
        BUY_SET = False

    # 브라우저 설정
    class Browser:
        """브라우저 설정"""
        # 헤드리스 모드 (False: 브라우저 표시, True: 백그라운드 실행)
        HEADLESS = False

        # 브라우저 창 크기
        WINDOW_WIDTH = 1920
        WINDOW_HEIGHT = 1080

        # 페이지 로드 타임아웃 (초)
        PAGE_LOAD_TIMEOUT = 30

        # 요소 대기 타임아웃 (초)
        ELEMENT_WAIT_TIMEOUT = 10

    # 로깅 설정
    class Logging:
        """로깅 설정"""
        LOG_FILE = "naver_store.log"
        LOG_LEVEL = "INFO"
        LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"


# 환경변수 템플릿 생성
ENV_TEMPLATE = """# 네이버 로그인 정보
NAVER_ID=your_naver_id
NAVER_PW=your_naver_password

# 스토어/상품 URL
STORE_URL=https://smartstore.naver.com/mymeringue
PRODUCT_URL=https://smartstore.naver.com/mymeringue/products/상품번호
"""


def create_env_template():
    """환경변수 템플릿 파일 생성"""
    env_path = os.path.join(os.path.dirname(__file__), ".env.example")
    with open(env_path, "w", encoding="utf-8") as f:
        f.write(ENV_TEMPLATE)
    print(f"환경변수 템플릿이 생성되었습니다: {env_path}")


if __name__ == "__main__":
    create_env_template()
