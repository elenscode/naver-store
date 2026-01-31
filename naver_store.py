"""
네이버 스마트스토어 자동 주문 모듈
Selenium을 사용한 브라우저 자동화
"""
import time
import logging
from datetime import datetime
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
)
from webdriver_manager.chrome import ChromeDriverManager

from config import Config

logger = logging.getLogger(__name__)


class NaverStoreAutomation:
    """네이버 스마트스토어 자동 주문 클래스"""

    def __init__(self):
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        self.is_logged_in = False

    def setup_driver(self) -> None:
        """Chrome WebDriver 설정"""
        options = Options()

        if Config.Browser.HEADLESS:
            options.add_argument("--headless")

        # 기본 옵션
        options.add_argument(f"--window-size={Config.Browser.WINDOW_WIDTH},{Config.Browser.WINDOW_HEIGHT}")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")

        # 자동화 탐지 우회
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        # User-Agent 설정
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        # WebDriver 초기화
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.set_page_load_timeout(Config.Browser.PAGE_LOAD_TIMEOUT)

        # 자동화 탐지 우회 스크립트
        self.driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                })
                """
            },
        )

        self.wait = WebDriverWait(self.driver, Config.Browser.ELEMENT_WAIT_TIMEOUT)
        logger.info("Chrome WebDriver 초기화 완료")

    def login_naver(self) -> bool:
        """네이버 로그인"""
        if not Config.NAVER_ID or not Config.NAVER_PW:
            logger.error("네이버 로그인 정보가 설정되지 않았습니다.")
            return False

        try:
            logger.info("네이버 로그인 시도 중...")
            self.driver.get("https://nid.naver.com/nidlogin.login")
            time.sleep(2)

            # ID 입력
            id_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "id"))
            )
            # 복사-붙여넣기 방식으로 입력 (자동화 탐지 우회)
            self.driver.execute_script(
                f"arguments[0].value = '{Config.NAVER_ID}'", id_input
            )

            # PW 입력
            pw_input = self.driver.find_element(By.ID, "pw")
            self.driver.execute_script(
                f"arguments[0].value = '{Config.NAVER_PW}'", pw_input
            )

            time.sleep(0.5)

            # 로그인 버튼 클릭
            login_btn = self.driver.find_element(By.ID, "log.login")
            login_btn.click()

            time.sleep(3)

            # 로그인 성공 확인
            if "nid.naver.com" not in self.driver.current_url:
                self.is_logged_in = True
                logger.info("네이버 로그인 성공!")
                return True
            else:
                # CAPTCHA나 추가 인증이 필요할 수 있음
                logger.warning("로그인 추가 인증이 필요할 수 있습니다. 수동으로 완료해주세요.")
                input("로그인 완료 후 Enter를 눌러주세요...")
                self.is_logged_in = True
                return True

        except Exception as e:
            logger.error(f"로그인 실패: {e}")
            return False

    def go_to_product_page(self) -> bool:
        """상품 페이지로 이동"""
        if not Config.PRODUCT_URL:
            logger.error("상품 URL이 설정되지 않았습니다.")
            return False

        try:
            logger.info(f"상품 페이지로 이동: {Config.PRODUCT_URL}")
            self.driver.get(Config.PRODUCT_URL)
            time.sleep(2)
            return True
        except Exception as e:
            logger.error(f"상품 페이지 이동 실패: {e}")
            return False

    def wait_for_open_time(self, target_hour: int = 22, target_minute: int = 0) -> None:
        """오픈 시간까지 대기 (59초 전 진입)"""
        logger.info(f"오픈 시간 대기 중... (목표: {target_hour}:{target_minute:02d})")

        while True:
            now = datetime.now()

            # 목표 시간 59초 전 계산
            target_seconds = target_hour * 3600 + target_minute * 60
            current_seconds = now.hour * 3600 + now.minute * 60 + now.second
            pre_open_time = target_seconds - Config.PRE_OPEN_SECONDS

            if current_seconds >= pre_open_time:
                logger.info("오픈 시간 59초 전 도달! 페이지 새로고침 준비...")
                break

            remaining = pre_open_time - current_seconds
            if remaining > 60:
                logger.info(f"오픈까지 약 {remaining // 60}분 {remaining % 60}초 남음")
                time.sleep(30)
            else:
                time.sleep(1)

    def refresh_until_available(self) -> bool:
        """상품 구매 가능할 때까지 새로고침"""
        logger.info("상품 구매 가능 여부 확인 중... (새로고침 반복)")

        for attempt in range(Config.MAX_RETRY_COUNT):
            try:
                self.driver.refresh()
                time.sleep(Config.REFRESH_INTERVAL_MS / 1000)

                # 구매하기 버튼 확인
                buy_button = self.find_buy_button()
                if buy_button and buy_button.is_enabled():
                    logger.info(f"구매 가능! (시도 횟수: {attempt + 1})")
                    return True

                # 품절 표시 확인
                if self.check_sold_out():
                    logger.warning(f"품절 상태 (시도 {attempt + 1}/{Config.MAX_RETRY_COUNT})")

            except Exception as e:
                logger.debug(f"새로고침 중 오류 (무시): {e}")

        logger.error("최대 재시도 횟수 초과")
        return False

    def find_buy_button(self):
        """구매하기 버튼 찾기"""
        selectors = [
            "._23Rqax1LBh",  # 네이버 스마트스토어 구매하기 버튼 클래스
            "button[class*='buy']",
            "button[class*='order']",
            "//button[contains(text(), '구매하기')]",
            "//button[contains(text(), '바로구매')]",
            "//a[contains(text(), '구매하기')]",
        ]

        for selector in selectors:
            try:
                if selector.startswith("//"):
                    element = self.driver.find_element(By.XPATH, selector)
                else:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                return element
            except NoSuchElementException:
                continue

        return None

    def check_sold_out(self) -> bool:
        """품절 여부 확인"""
        sold_out_indicators = [
            "품절",
            "SOLD OUT",
            "sold out",
            "일시품절",
        ]

        page_source = self.driver.page_source
        return any(indicator in page_source for indicator in sold_out_indicators)

    def select_options(self) -> bool:
        """상품 옵션 선택"""
        try:
            # 수량 설정
            if Config.ProductOptions.QUANTITY > 1:
                quantity_input = self.driver.find_element(
                    By.CSS_SELECTOR, "input[type='number']"
                )
                quantity_input.clear()
                quantity_input.send_keys(str(Config.ProductOptions.QUANTITY))

            # 보냉포장 옵션 선택 (있는 경우)
            if Config.ProductOptions.ADD_COLD_PACKAGING:
                try:
                    cold_pack_option = self.driver.find_element(
                        By.XPATH, "//*[contains(text(), '보냉포장')]"
                    )
                    cold_pack_option.click()
                    logger.info("보냉포장 옵션 선택됨")
                except NoSuchElementException:
                    logger.info("보냉포장 옵션을 찾을 수 없음 (무시)")

            return True
        except Exception as e:
            logger.warning(f"옵션 선택 중 오류: {e}")
            return True  # 옵션 선택 실패해도 계속 진행

    def click_buy_button(self) -> bool:
        """구매하기 버튼 클릭"""
        try:
            buy_button = self.find_buy_button()
            if buy_button:
                # 스크롤하여 버튼이 보이게 함
                self.driver.execute_script(
                    "arguments[0].scrollIntoView(true);", buy_button
                )
                time.sleep(0.3)

                # 클릭
                try:
                    buy_button.click()
                except ElementClickInterceptedException:
                    self.driver.execute_script("arguments[0].click();", buy_button)

                logger.info("구매하기 버튼 클릭 완료!")
                return True
            else:
                logger.error("구매하기 버튼을 찾을 수 없습니다.")
                return False
        except Exception as e:
            logger.error(f"구매하기 버튼 클릭 실패: {e}")
            return False

    def proceed_to_checkout(self) -> bool:
        """결제 페이지로 진행"""
        try:
            time.sleep(2)

            # 바로구매 또는 주문하기 버튼 찾기
            checkout_selectors = [
                "//button[contains(text(), '바로구매')]",
                "//button[contains(text(), '주문하기')]",
                "//button[contains(text(), '결제하기')]",
                "button[class*='checkout']",
                "button[class*='order']",
            ]

            for selector in checkout_selectors:
                try:
                    if selector.startswith("//"):
                        element = self.wait.until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                    else:
                        element = self.wait.until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                        )
                    element.click()
                    logger.info("결제 페이지로 이동 중...")
                    return True
                except (TimeoutException, NoSuchElementException):
                    continue

            logger.warning("결제 버튼을 찾을 수 없습니다. 수동으로 진행해주세요.")
            return False

        except Exception as e:
            logger.error(f"결제 페이지 이동 실패: {e}")
            return False

    def complete_order(self) -> bool:
        """주문 완료 (결제는 수동)"""
        try:
            time.sleep(3)

            # 결제 페이지에서 필요한 정보 확인
            logger.info("=" * 50)
            logger.info("결제 페이지에 도달했습니다!")
            logger.info("배송지 및 결제 수단을 확인하고 결제를 완료해주세요.")
            logger.info("=" * 50)

            # 자동 결제는 위험하므로 여기서 멈춤
            # 사용자가 직접 결제 완료
            input("결제 완료 후 Enter를 눌러주세요...")

            return True

        except Exception as e:
            logger.error(f"주문 완료 실패: {e}")
            return False

    def run_purchase_flow(self) -> bool:
        """전체 구매 프로세스 실행"""
        try:
            # 1. 드라이버 설정
            self.setup_driver()

            # 2. 로그인
            if not self.login_naver():
                return False

            # 3. 상품 페이지로 이동
            if not self.go_to_product_page():
                return False

            # 4. 오픈 시간 대기 (선택적)
            # self.wait_for_open_time(Config.SCHEDULE_HOUR, Config.SCHEDULE_MINUTE)

            # 5. 새로고침하며 구매 가능 대기
            if not self.refresh_until_available():
                logger.warning("상품 구매 불가 상태지만 계속 진행합니다...")

            # 6. 옵션 선택
            self.select_options()

            # 7. 구매하기 클릭
            if not self.click_buy_button():
                return False

            # 8. 결제 진행
            self.proceed_to_checkout()

            # 9. 주문 완료
            return self.complete_order()

        except Exception as e:
            logger.error(f"구매 프로세스 오류: {e}")
            return False

        finally:
            if self.driver:
                input("브라우저를 닫으려면 Enter를 누르세요...")
                self.driver.quit()

    def run_scheduled_purchase(self) -> bool:
        """스케줄된 구매 실행 (오픈 시간 대기 포함)"""
        try:
            # 1. 드라이버 설정
            self.setup_driver()

            # 2. 로그인
            if not self.login_naver():
                return False

            # 3. 상품 페이지로 이동
            if not self.go_to_product_page():
                return False

            # 4. 오픈 시간 59초 전까지 대기
            self.wait_for_open_time(Config.SCHEDULE_HOUR, Config.SCHEDULE_MINUTE)

            # 5. 오픈 시간에 맞춰 새로고침 시작
            logger.info("새로고침 시작!")
            if not self.refresh_until_available():
                logger.warning("상품 구매 불가 상태")

            # 6. 옵션 선택
            self.select_options()

            # 7. 구매하기 클릭
            if not self.click_buy_button():
                return False

            # 8. 결제 진행
            self.proceed_to_checkout()

            # 9. 주문 완료
            return self.complete_order()

        except Exception as e:
            logger.error(f"스케줄 구매 프로세스 오류: {e}")
            return False

        finally:
            if self.driver:
                input("브라우저를 닫으려면 Enter를 누르세요...")
                self.driver.quit()


def test_connection():
    """연결 테스트"""
    automation = NaverStoreAutomation()
    automation.setup_driver()
    automation.driver.get("https://www.naver.com")
    print("네이버 접속 성공!")
    time.sleep(3)
    automation.driver.quit()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

    print("테스트 모드 실행")
    test_connection()
