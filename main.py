import random
import os
import time
from dotenv import load_dotenv
from web3 import Web3
from eth_account import Account

# .env 파일 로드
load_dotenv()

# 환경 변수 가져오기
PRIVATE_KEY = os.getenv("PRIVATE_KEY")
MEMECORE_RPC_URL = os.getenv("MEMECORE_RPC_URL")
RECIPIENT_ADDRESS = os.getenv("RECIPIENT_ADDRESS")

NUM_TRANSACTIONS = 100
SEND_AMOUNT_M = 0.01
GAS_LIMIT = 21000
MIN_DELAY_SECONDS = 15  # 최소 대기 시간 (초)
MAX_DELAY_SECONDS = 25  # 최대 대기 시간 (초)

w3 = Web3(Web3.HTTPProvider(MEMECORE_RPC_URL))

# 연결 체크
if not w3.is_connected():
    print("❌ RPC에 연결되지 않았습니다. MEMECORE_RPC_URL을 확인하세요.")
    exit()

try:
    # Account.from_key 혹은 Account.sign_transaction 사용 권장
    account = Account.from_key(PRIVATE_KEY)
    sender_address = account.address
    print(f"✅ 연결된 지갑 주소: {sender_address}")
    print(f"✅ 현재 블록 번호: {w3.eth.block_number}")
except Exception as e:
    print(f"❌ 개인키 로드 오류: {e}")
    exit()

def get_raw_from_signed(signed):
    """
    signed: eth-account SignedTransaction 객체(또는 dict 유사)
    반환: raw transaction bytes 혹은 None
    """
    # 1) 속성 접근 시도 (camelCase)
    if hasattr(signed, "rawTransaction"):
        return signed.rawTransaction
    # 2) snake_case 접근
    if hasattr(signed, "raw_transaction"):
        return signed.raw_transaction
    # 3) dict-like 접근 (일부 버전/환경)
    try:
        if isinstance(signed, dict):
            return signed.get("rawTransaction") or signed.get("raw_transaction")
    except Exception:
        pass
    return None

for i in range(NUM_TRANSACTIONS):
    try:
        # nonce: pending 포함으로 가져오기
        nonce = w3.eth.get_transaction_count(sender_address, "pending")

        tx = {
            "nonce": nonce,
            "to": RECIPIENT_ADDRESS,
            "value": w3.to_wei(SEND_AMOUNT_M, "ether"),
            "gas": GAS_LIMIT,
            "gasPrice": w3.eth.gas_price,
            "chainId": w3.eth.chain_id,
        }

        # 서명: eth_account.Account.sign_transaction 사용
        signed_tx = Account.sign_transaction(tx, PRIVATE_KEY)

        # raw bytes 추출 (버전 차이 대응)
        raw = get_raw_from_signed(signed_tx)
        if raw is None:
            # 디버그 도움용: 속성들 출력해서 원인 확인 가능
            print("❌ SignedTransaction에서 raw 트랜잭션을 찾을 수 없습니다. signed_tx 내용:")
            print(dir(signed_tx))
            # 혹은 repr 출력
            print(repr(signed_tx))
            raise RuntimeError("raw transaction not found on signed transaction object")

        tx_hash = w3.eth.send_raw_transaction(raw)
        tx_hex = w3.to_hex(tx_hash)
        print(f"💰 Nonce: {nonce}, 금액: {SEND_AMOUNT_M}, 해시: {tx_hex}")
        print(f"--- 거래 #{i + 1}/{NUM_TRANSACTIONS} 전송 완료 ---")

        # 마이닝 대기
        print(f"⏳ 거래 {tx_hex[:10]}... 블록 포함 대기 중...")
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=600)

        if receipt.status == 1:
            print("✅ 거래 성공적으로 마이닝 및 확정 완료.")
        else:
            print("❌ 거래는 마이닝되었으나 실패 상태입니다.")

        random_delay = random.uniform(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS)
        print(f"😴 다음 거래까지 {random_delay:.2f}초 동안 대기합니다.")
        time.sleep(random_delay)

    except Exception as e:
        print(f"❌ 거래 #{i + 1} 전송 중 오류 발생: {e}")
        time.sleep(5)
        continue


print("\n🎉 자동 전송 작업 완료.")

