#!/usr/bin/env python3
# interview_coach.py
# Raspberry Pi 4 + Picamera2 + OpenCV + FER
# LED + Passive Buzzer(PWM) + CSV Log
# ✅ 색상 문제 해결: Picamera2 format="BGR888" 강제 적용

from picamera2 import Picamera2
import cv2
import time
import csv
import os
from datetime import datetime
from fer.fer import FER
import RPi.GPIO as GPIO

# -------------------
# GPIO 핀 설정
# -------------------
PIN_LED_GREEN  = 22
PIN_LED_YELLOW = 23
PIN_LED_RED    = 24
PIN_BUZZER     = 17   # passive buzzer

# -------------------
# 감정 설정
# -------------------
CSV_LOG_FILE = "emotion_log.csv"
BUZZER_EMOTIONS = {'angry', 'fear', 'disgust', 'sad'}

# -------------------
# GPIO 초기화
# -------------------
GPIO.setmode(GPIO.BCM)
GPIO.setup(PIN_LED_GREEN, GPIO.OUT)
GPIO.setup(PIN_LED_YELLOW, GPIO.OUT)
GPIO.setup(PIN_LED_RED, GPIO.OUT)
GPIO.setup(PIN_BUZZER, GPIO.OUT)

# ✅ 패시브 부저 PWM ("삐" 소리 출력)
def buzz(duration=0.5, freq=1000):
    pwm = GPIO.PWM(PIN_BUZZER, freq)
    pwm.start(50)
    time.sleep(duration)
    pwm.stop()

def set_leds(state):
    GPIO.output(PIN_LED_GREEN,  state == 'green')
    GPIO.output(PIN_LED_YELLOW, state == 'yellow')
    GPIO.output(PIN_LED_RED,    state == 'red')

# -------------------
# CSV 저장 준비
# -------------------
def ensure_csv():
    if not os.path.exists(CSV_LOG_FILE):
        with open(CSV_LOG_FILE, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'emotion', 'score'])

def log_emotion(ts, emotion, score):
    with open(CSV_LOG_FILE, mode='a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([ts, emotion, f"{score:.4f}"])

# -------------------
# FER 감정 분석 모델 로드
# -------------------
print("FER 모델 로딩 중... (잠시 기다리세요)")
detector = FER(mtcnn=True)
print("✅ FER 준비 완료")

# -------------------
# ✅ Picamera2 초기화 (BGR888 강제 → 색상 문제 완전 해결)
# -------------------
picam2 = Picamera2()
cam_config = picam2.create_preview_configuration(
    main={"size": (640, 480), "format": "BGR888"}   # ✅ 3채널 BGR 출력 강제
)
picam2.configure(cam_config)
picam2.start()
print("📷 카메라 연결됨 (색상 정상 출력)")

ensure_csv()

print("\n✅ AI 면접 코치 실행 시작 (Q 눌러 종료)\n")

last_buzz_time = 0

try:
    while True:
        frame = picam2.capture_array()

        # ✅ 변환 제거 (이미 BGR 형식이므로 색 반전 없음)
        # frame = cv2.cvtColor(... ) ← 필요 없음!!

        faces = detector.detect_emotions(frame)
        set_leds('off')

        if faces:
            face = faces[0]
            (x, y, w, h) = face['box']
            emotion, score = detector.top_emotion(frame)
            if emotion is None:
                emotion, score = 'neutral', 0.0

            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, f"{emotion} ({score:.2f})", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

            # LED 반응
            if emotion in ['happy', 'neutral']:
                set_leds('green')
            elif emotion == 'surprise':
                set_leds('yellow')
            else:
                set_leds('red')

            # 부저 (3초마다 반복 울림)
            if emotion in BUZZER_EMOTIONS and score > 0.4:
                now = time.time()
                if now - last_buzz_time >= 3:
                    buzz(0.5)
                    last_buzz_time = now

            # CSV 저장
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_emotion(timestamp, emotion, score)

        else:
            set_leds('red')
            cv2.putText(frame, "No face detected", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        cv2.putText(frame, "AI Interview Coach  (Press Q to quit)",
                    (10, frame.shape[0] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200,200,200), 1)

        cv2.imshow("AI Interview Coach", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("\n사용자 종료")

finally:
    print("\n🧹 종료 및 GPIO 정리 중...")
    picam2.stop()
    GPIO.cleanup()
    cv2.destroyAllWindows()
    print("✅ 종료 완료 (CSV 저장됨 →", CSV_LOG_FILE, ")")