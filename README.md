# 네이버 스마트스토어 자동 주문 스케줄러

마이머랭 등 네이버 스마트스토어 한정판 상품을 자동으로 구매하기 위한 Python 스케줄러입니다.

## 주요 기능

- **스케줄 구매**: 매주 금요일 22시 오픈에 맞춰 자동 실행
- **59초 전 진입**: 오픈 59초 전에 페이지 진입하여 대기
- **자동 새로고침**: 품절 시 자동으로 새로고침하며 재시도
- **옵션 선택**: 보냉포장, 수량 등 옵션 자동 선택
- **자동화 탐지 우회**: Selenium 자동화 탐지 우회 기능 적용

## 설치

### 1. 요구사항

- Python 3.8 이상
- Chrome 브라우저

### 2. 의존성 설치

```bash
pip install -r requirements.txt
```

### 3. 환경변수 설정

`.env.example` 파일을 `.env`로 복사하고 정보를 입력하세요:

```bash
cp .env.example .env
```

`.env` 파일 내용:
```
NAVER_ID=네이버아이디
NAVER_PW=네이버비밀번호
STORE_URL=https://smartstore.naver.com/mymeringue
PRODUCT_URL=https://smartstore.naver.com/mymeringue/products/상품번호
```

## 사용법

### 설정 상태 확인

```bash
python scheduler.py --status
```

### 테스트 모드 (로그인 테스트)

```bash
python scheduler.py --test
```

### 즉시 실행

```bash
python scheduler.py --now
```

### 오픈 시간 대기 모드

오픈 시간(금요일 22시)까지 대기한 후 자동으로 구매를 시도합니다:

```bash
python scheduler.py --wait
```

### 스케줄러 모드

백그라운드에서 실행하며 매주 금요일 22시에 자동으로 구매를 시도합니다:

```bash
python scheduler.py
```

## 설정 변경

`config.py` 파일에서 다양한 설정을 변경할 수 있습니다:

```python
# 스케줄 설정
SCHEDULE_DAY = "friday"      # 실행 요일
SCHEDULE_HOUR = 22           # 실행 시간 (시)
SCHEDULE_MINUTE = 0          # 실행 시간 (분)

# 상품 옵션
class ProductOptions:
    QUANTITY = 1                    # 수량
    ADD_COLD_PACKAGING = True       # 보냉포장 추가
    BUY_SET = False                 # 6개 세트 구매

# 브라우저 설정
class Browser:
    HEADLESS = False               # 백그라운드 실행 여부
```

## 마이머랭 구매 정보

| 항목 | 내용 |
|------|------|
| 오픈 시간 | 매주 금요일 22:00 |
| 가격 | 개당 4,500원 / 6개 세트 27,000원 |
| 배송비 | 5,000원 |
| 보냉포장 | 1,000원 추가 |
| 배송 | 주문 순서대로 제작, 순차 발송 |

## 구매 전략

1. **59초 전 진입**: 오픈 시간 59초 전에 상품 페이지에 진입
2. **빠른 새로고침**: 오픈 직후 빠르게 새로고침하여 구매 버튼 활성화 확인
3. **미리 로그인**: 네이버에 미리 로그인하여 결제 시간 단축
4. **결제 수단 저장**: 네이버페이에 결제 수단을 미리 등록

## 주의사항

- 이 도구는 개인 사용 목적으로만 사용하세요
- 과도한 요청으로 인한 IP 차단 등의 불이익은 사용자 책임입니다
- 결제는 보안상 자동으로 진행되지 않으며, 수동으로 완료해야 합니다
- 네이버 로그인 시 캡차나 2차 인증이 발생할 수 있습니다

## 문제 해결

### 로그인 실패

- 캡차가 발생하면 수동으로 입력 후 Enter를 눌러 진행
- 2차 인증이 필요한 경우 수동으로 완료 후 Enter

### 구매 버튼을 찾을 수 없음

- 상품 페이지 구조가 변경되었을 수 있습니다
- `naver_store.py`의 `find_buy_button()` 함수에서 선택자를 업데이트하세요

### ChromeDriver 오류

- Chrome 브라우저가 최신 버전인지 확인하세요
- `webdriver-manager`가 자동으로 적절한 드라이버를 다운로드합니다

## 라이선스

개인 사용 목적으로만 사용하세요.
