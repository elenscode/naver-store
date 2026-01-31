#!/usr/bin/env python3
"""
네이버 스마트스토어 자동 주문 스케줄러
매주 금요일 22시 오픈에 맞춰 자동 구매 시도

사용법:
    python scheduler.py              # 스케줄러 모드 (금요일 22시 자동 실행)
    python scheduler.py --now        # 즉시 실행 모드
    python scheduler.py --test       # 테스트 모드 (로그인만 테스트)
    python scheduler.py --wait       # 대기 모드 (오픈 시간까지 대기 후 실행)
"""
import argparse
import logging
import sys
import time
from datetime import datetime, timedelta

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
import colorlog

from config import Config
from naver_store import NaverStoreAutomation


def setup_logging():
    """컬러 로깅 설정"""
    handler = colorlog.StreamHandler()
    handler.setFormatter(
        colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s - %(levelname)s - %(message)s",
            log_colors={
                "DEBUG": "cyan",
                "INFO": "green",
                "WARNING": "yellow",
                "ERROR": "red",
                "CRITICAL": "red,bg_white",
            },
        )
    )

    # 파일 핸들러
    file_handler = logging.FileHandler(
        Config.Logging.LOG_FILE, encoding="utf-8"
    )
    file_handler.setFormatter(
        logging.Formatter(Config.Logging.LOG_FORMAT)
    )

    # 루트 로거 설정
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, Config.Logging.LOG_LEVEL))
    logger.addHandler(handler)
    logger.addHandler(file_handler)

    return logger


logger = setup_logging()


def scheduled_job():
    """스케줄된 작업 실행"""
    logger.info("=" * 60)
    logger.info("스케줄된 구매 작업 시작!")
    logger.info(f"현재 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    automation = NaverStoreAutomation()
    success = automation.run_scheduled_purchase()

    if success:
        logger.info("구매 프로세스 완료!")
    else:
        logger.error("구매 프로세스 실패")

    return success


def run_now():
    """즉시 실행"""
    logger.info("=" * 60)
    logger.info("즉시 구매 모드 실행!")
    logger.info(f"현재 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    automation = NaverStoreAutomation()
    success = automation.run_purchase_flow()

    if success:
        logger.info("구매 프로세스 완료!")
    else:
        logger.error("구매 프로세스 실패")

    return success


def run_with_wait():
    """오픈 시간까지 대기 후 실행"""
    logger.info("=" * 60)
    logger.info("대기 모드 실행! 오픈 시간까지 대기합니다.")
    logger.info(f"오픈 시간: 매주 {Config.SCHEDULE_DAY} {Config.SCHEDULE_HOUR}:{Config.SCHEDULE_MINUTE:02d}")
    logger.info("=" * 60)

    automation = NaverStoreAutomation()
    success = automation.run_scheduled_purchase()

    if success:
        logger.info("구매 프로세스 완료!")
    else:
        logger.error("구매 프로세스 실패")

    return success


def test_mode():
    """테스트 모드 - 로그인 및 연결 테스트"""
    logger.info("=" * 60)
    logger.info("테스트 모드 실행")
    logger.info("=" * 60)

    automation = NaverStoreAutomation()

    try:
        # 드라이버 설정
        automation.setup_driver()
        logger.info("WebDriver 설정 완료")

        # 로그인 테스트
        if automation.login_naver():
            logger.info("로그인 테스트 성공!")
        else:
            logger.error("로그인 테스트 실패")
            return False

        # 상품 페이지 접근 테스트
        if Config.PRODUCT_URL:
            if automation.go_to_product_page():
                logger.info("상품 페이지 접근 테스트 성공!")

                # 구매 버튼 확인
                buy_btn = automation.find_buy_button()
                if buy_btn:
                    logger.info("구매 버튼 발견!")
                else:
                    logger.warning("구매 버튼을 찾을 수 없음 (품절 또는 오픈 전)")
            else:
                logger.error("상품 페이지 접근 실패")
        else:
            logger.warning("PRODUCT_URL이 설정되지 않아 상품 페이지 테스트 스킵")

        logger.info("테스트 완료!")
        input("브라우저를 닫으려면 Enter를 누르세요...")
        return True

    except Exception as e:
        logger.error(f"테스트 중 오류: {e}")
        return False

    finally:
        if automation.driver:
            automation.driver.quit()


def run_scheduler():
    """스케줄러 실행"""
    logger.info("=" * 60)
    logger.info("네이버 스토어 자동 주문 스케줄러 시작")
    logger.info(f"스케줄: 매주 {Config.SCHEDULE_DAY} {Config.SCHEDULE_HOUR}:{Config.SCHEDULE_MINUTE:02d}")
    logger.info("=" * 60)

    scheduler = BlockingScheduler()

    # 매주 금요일 22시에 실행 (실제로는 21:59에 시작해서 대기)
    # 21:55에 시작하여 충분한 준비 시간 확보
    pre_start_minute = Config.SCHEDULE_MINUTE - 5
    if pre_start_minute < 0:
        pre_start_hour = Config.SCHEDULE_HOUR - 1
        pre_start_minute = 60 + pre_start_minute
    else:
        pre_start_hour = Config.SCHEDULE_HOUR

    trigger = CronTrigger(
        day_of_week=Config.SCHEDULE_DAY[:3],  # 'fri'
        hour=pre_start_hour,
        minute=pre_start_minute,
    )

    scheduler.add_job(
        scheduled_job,
        trigger=trigger,
        id="naver_store_purchase",
        name="네이버 스토어 자동 구매",
        replace_existing=True,
    )

    # 다음 실행 시간 표시
    next_run = scheduler.get_job("naver_store_purchase").next_run_time
    logger.info(f"다음 실행 예정: {next_run}")

    try:
        logger.info("스케줄러가 실행 중입니다. 종료하려면 Ctrl+C를 누르세요.")
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("스케줄러 종료")
        scheduler.shutdown()


def print_config_status():
    """현재 설정 상태 출력"""
    print("\n" + "=" * 60)
    print("현재 설정 상태")
    print("=" * 60)
    print(f"스토어: {Config.STORE_NAME}")
    print(f"스토어 URL: {Config.STORE_URL}")
    print(f"상품 URL: {Config.PRODUCT_URL or '(미설정)'}")
    print(f"네이버 ID: {'설정됨' if Config.NAVER_ID else '미설정'}")
    print(f"네이버 PW: {'설정됨' if Config.NAVER_PW else '미설정'}")
    print(f"스케줄: 매주 {Config.SCHEDULE_DAY} {Config.SCHEDULE_HOUR}:{Config.SCHEDULE_MINUTE:02d}")
    print(f"보냉포장: {'예' if Config.ProductOptions.ADD_COLD_PACKAGING else '아니오'}")
    print(f"수량: {Config.ProductOptions.QUANTITY}개")
    print("=" * 60 + "\n")


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(
        description="네이버 스마트스토어 자동 주문 스케줄러",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  python scheduler.py              스케줄러 모드 (금요일 22시 자동 실행)
  python scheduler.py --now        즉시 구매 실행
  python scheduler.py --wait       오픈 시간까지 대기 후 실행
  python scheduler.py --test       연결 및 로그인 테스트
  python scheduler.py --status     현재 설정 상태 확인

환경변수 설정:
  .env 파일에 다음 내용을 설정하세요:
  NAVER_ID=네이버아이디
  NAVER_PW=네이버비밀번호
  PRODUCT_URL=구매할상품URL
        """
    )

    parser.add_argument(
        "--now", "-n",
        action="store_true",
        help="즉시 구매 실행"
    )
    parser.add_argument(
        "--wait", "-w",
        action="store_true",
        help="오픈 시간까지 대기 후 실행"
    )
    parser.add_argument(
        "--test", "-t",
        action="store_true",
        help="테스트 모드 (로그인 테스트)"
    )
    parser.add_argument(
        "--status", "-s",
        action="store_true",
        help="현재 설정 상태 확인"
    )

    args = parser.parse_args()

    # 설정 상태 출력
    print_config_status()

    # 필수 설정 확인
    if not args.status:
        if not Config.NAVER_ID or not Config.NAVER_PW:
            logger.error("네이버 로그인 정보가 설정되지 않았습니다.")
            logger.error(".env 파일에 NAVER_ID와 NAVER_PW를 설정해주세요.")
            sys.exit(1)

    # 모드 선택
    if args.status:
        # 상태만 출력하고 종료
        pass
    elif args.now:
        run_now()
    elif args.wait:
        run_with_wait()
    elif args.test:
        test_mode()
    else:
        run_scheduler()


if __name__ == "__main__":
    main()
