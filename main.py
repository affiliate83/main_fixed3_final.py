#!/usr/bin/env python3
"""
네이버 카페 완전 자동화 프로그램 (API 기반, v4.1 - HTML 포맷팅 및 인코딩 개선)
- OAuth 2.0 인증 및 토큰 자동 갱신
- 대량 게시글 자동화 (CSV 파일 기반)
- 올바른 네이버 카페 API 엔드포인트 사용
- 개선된 HTML 포맷팅 (가운데 정렬, 이미지 URL 링크)
- UTF-8 인코딩 문제 해결
- Tkinter GUI 인터페이스

수정 사항 (v4.1):
- UTF-8 인코딩 문제 해결
- HTML 가운데 정렬 스타일 적용
- 이미지에 클릭 가능한 URL 링크 추가
- CSV 구조 활용한 완전한 HTML 생성
- 더 나은 포맷팅과 스타일링
"""

import requests
import json
import time
import csv
import os
import webbrowser
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
from urllib.parse import urlencode, quote_plus
import urllib3
import unicodedata
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 네이버 API 설정
DEFAULT_CLIENT_ID = "KqPmiwjYXgTKM6SVfQM9"
DEFAULT_CLIENT_SECRET = "dZ_qH66f2y"
REDIRECT_URI = "http://localhost:8765/callback"
TOKEN_FILE = 'naver_tokens.json'

class NaverCafeAutomation:
    def __init__(self):
        # 네이버 API 설정 초기화
        self.client_id = DEFAULT_CLIENT_ID
        self.client_secret = DEFAULT_CLIENT_SECRET
        self.redirect_uri = REDIRECT_URI
        
        # 토큰 정보
        self.access_token = None
        self.refresh_token = None
        self.token_expires_at = 0
        
        # GUI 설정
        self.root = tk.Tk()
        self.setup_gui()
        
    def setup_gui(self):
        """GUI 인터페이스 설정"""
        self.root.title("네이버 카페 자동화 프로그램 v4.1 (HTML 포맷팅 개선)")
        self.root.geometry("850x750")
        
        # 스타일 설정
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TLabel", font=("Arial", 10))
        style.configure("TButton", font=("Arial", 10, "bold"), padding=6)
        style.configure("TEntry", font=("Arial", 10))

        # 메인 프레임
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # 제목
        title_label = ttk.Label(main_frame, text="네이버 카페 자동화 프로그램 v4.1", font=("Arial", 18, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 25))
        
        # 인증 섹션
        auth_frame = ttk.LabelFrame(main_frame, text="🔑 인증 설정", padding="15")
        auth_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        auth_frame.columnconfigure(1, weight=1)

        # 로그인 버튼
        self.login_btn = ttk.Button(auth_frame, text="네이버 로그인 (토큰 재발급)", command=self.start_login)
        self.login_btn.grid(row=0, column=0, padx=(0, 20), sticky=tk.W)
        
        # 인증 상태
        self.auth_status = ttk.Label(auth_frame, text="인증 필요", foreground="red", font=("Arial", 10, "bold"))
        self.auth_status.grid(row=0, column=1, sticky=tk.W)
        
        # API 개선 알림 메시지
        api_info_text = "✅ v4.1: HTML 포맷팅 및 인코딩 문제 해결\n✅ 이미지 URL 링크 및 가운데 정렬 적용"
        api_info = ttk.Label(auth_frame, text=api_info_text, foreground="blue", font=("Arial", 9))
        api_info.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(5,0))

        # 카페 설정 섹션
        cafe_frame = ttk.LabelFrame(main_frame, text="⚙️ 카페 및 메뉴 설정", padding="15")
        cafe_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        cafe_frame.columnconfigure(1, weight=1)
        cafe_frame.columnconfigure(3, weight=1)
        
        # 카페 ID
        ttk.Label(cafe_frame, text="카페 ID (clubId):").grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 5))
        self.cafe_id_var = tk.StringVar(value="31567686")
        ttk.Entry(cafe_frame, textvariable=self.cafe_id_var, width=25).grid(row=0, column=1, padx=(5, 20), sticky=(tk.W, tk.E))
        
        # 메뉴 ID
        ttk.Label(cafe_frame, text="메뉴 ID (menuId):").grid(row=0, column=2, sticky=tk.W, pady=5, padx=(20, 5))
        self.menu_id_var = tk.StringVar(value="2")
        ttk.Entry(cafe_frame, textvariable=self.menu_id_var, width=20).grid(row=0, column=3, padx=(5, 0), sticky=(tk.W, tk.E))
        
        # 게시글 설정 섹션
        post_frame = ttk.LabelFrame(main_frame, text="📝 단일 게시글 작성", padding="15")
        post_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        post_frame.columnconfigure(1, weight=1)

        # 제목
        ttk.Label(post_frame, text="제목:").grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 5))
        self.title_var = tk.StringVar(value="API 자동화 테스트 v4.1 (HTML 개선)")
        ttk.Entry(post_frame, textvariable=self.title_var, width=70).grid(row=0, column=1, columnspan=2, padx=(5, 0), sticky=(tk.W, tk.E))
        
        # 내용
        ttk.Label(post_frame, text="내용:").grid(row=1, column=0, sticky=tk.W, pady=(10, 0), padx=(0, 5))
        self.content_text = scrolledtext.ScrolledText(post_frame, width=70, height=6, font=("Arial", 10))
        self.content_text.grid(row=1, column=1, columnspan=2, padx=(5, 0), pady=(10, 10), sticky=(tk.W, tk.E))
        self.content_text.insert("1.0", "안녕하세요! 네이버 카페 API v4.1로 작성된 게시글입니다.\n\nHTML 포맷팅과 이미지 URL 링크가 개선되었습니다.")
        
        # 이미지 파일 선택
        ttk.Label(post_frame, text="이미지 파일:").grid(row=2, column=0, sticky=tk.W, pady=(5, 0), padx=(0, 5))
        self.image_path_var = tk.StringVar()
        ttk.Entry(post_frame, textvariable=self.image_path_var, width=50).grid(row=2, column=1, padx=(5, 5), pady=(5, 0), sticky=(tk.W, tk.E))
        ttk.Button(post_frame, text="파일 선택", command=self.select_image_file).grid(row=2, column=2, pady=(5, 0))
        
        # CSV 파일 섹션
        csv_frame = ttk.LabelFrame(main_frame, text="📁 CSV 파일 기반 대량 자동화", padding="15")
        csv_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        csv_frame.columnconfigure(1, weight=1)

        # CSV 파일 선택
        ttk.Label(csv_frame, text="CSV 파일 경로:").grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 5))
        self.csv_path_var = tk.StringVar()
        ttk.Entry(csv_frame, textvariable=self.csv_path_var, width=50).grid(row=0, column=1, padx=(5, 5), sticky=(tk.W, tk.E))
        ttk.Button(csv_frame, text="파일 선택", command=self.select_csv).grid(row=0, column=2)
        
        # 이미지 폴더 선택 (CSV 자동화용)
        ttk.Label(csv_frame, text="이미지 폴더:").grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 5))
        self.image_folder_var = tk.StringVar()
        ttk.Entry(csv_frame, textvariable=self.image_folder_var, width=50).grid(row=1, column=1, padx=(5, 5), sticky=(tk.W, tk.E))
        ttk.Button(csv_frame, text="폴더 선택", command=self.select_image_folder).grid(row=1, column=2)
        
        # CSV 샘플 생성
        ttk.Button(csv_frame, text="CSV 샘플 생성", command=self.create_csv_sample).grid(row=2, column=0, pady=(10, 0))
        
        # 실행 버튼들
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=3, pady=(20, 10))
        
        # 단일 게시글 작성
        self.single_post_btn = ttk.Button(button_frame, text="🚀 단일 게시글 작성 실행", command=self.post_single_article)
        self.single_post_btn.grid(row=0, column=0, padx=(0, 20))
        
        # CSV 자동화
        self.csv_automation_btn = ttk.Button(button_frame, text="🔥 CSV 자동화 실행 (대량)", command=self.run_csv_automation)
        self.csv_automation_btn.grid(row=0, column=1, padx=(20, 0))
        
        # 로그 섹션
        log_frame = ttk.LabelFrame(main_frame, text="📢 실행 로그", padding="15")
        log_frame.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(15, 0))
        
        self.log_text = scrolledtext.ScrolledText(log_frame, width=80, height=15, font=("Courier New", 9))
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 그리드 가중치 설정
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(6, weight=1)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
    def log_message(self, message):
        """로그 메시지 출력"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{timestamp}] {message}\n"
        self.log_text.insert(tk.END, log_msg)
        self.log_text.see(tk.END)
        self.root.update()
        
    def normalize_text(self, s):
        """CSV에서 읽은 문자열을 안전하게 정규화"""
        if not isinstance(s, str):
            return ''
        return unicodedata.normalize('NFC', s)
        
    def start_login(self):
        """네이버 로그인 시작"""
        self.log_message("🔑 네이버 로그인을 시작합니다.")
        
        # OAuth 2.0 인증 URL 생성 (카페 API 권한 포함)
        state = f"auth_{int(time.time())}"
        auth_url = f"https://nid.naver.com/oauth2.0/authorize?response_type=code&client_id={self.client_id}&redirect_uri={quote_plus(self.redirect_uri)}&state={state}&scope=cafe"
        
        # 브라우저에서 인증 페이지 열기
        webbrowser.open(auth_url)
        
        self.log_message("🌐 브라우저에서 네이버 로그인을 완료하고, 리디렉션된 URL의 'code' 파라미터 값을 복사하세요.")
        self.log_message("⚠️ 리디렉션된 페이지는 오류가 발생해도 상관없습니다. 주소창에서 code=... 값을 복사하세요.")
        
        # 인증 코드 입력 다이얼로그
        self.show_code_input_dialog(state)
        
    def show_code_input_dialog(self, state):
        """인증 코드 입력 다이얼로그"""
        dialog = tk.Toplevel(self.root)
        dialog.title("인증 코드 입력")
        dialog.geometry("500x180")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="브라우저 주소창에서 'code=' 이후의 값을 복사하여 입력하세요:", font=("Arial", 10)).pack(pady=10)
        
        code_var = tk.StringVar()
        code_entry = ttk.Entry(dialog, textvariable=code_var, width=50, font=("Arial", 10))
        code_entry.pack(pady=5, padx=20)
        code_entry.focus()
        
        def submit_code():
            code = code_var.get().strip()
            if code:
                dialog.destroy()
                threading.Thread(target=self.get_access_token, args=(code, state), daemon=True).start()
            else:
                messagebox.showerror("오류", "인증 코드를 입력해주세요.")
        
        ttk.Button(dialog, text="확인 및 토큰 발급", command=submit_code).pack(pady=10)
        code_entry.bind('<Return>', lambda e: submit_code())
        
    def get_access_token(self, code, state):
        """액세스 토큰 및 리프레시 토큰 발급"""
        self.log_message("🔑 액세스 토큰을 발급받는 중...")
        
        token_url = "https://nid.naver.com/oauth2.0/token"
        params = {
            'grant_type': 'authorization_code',
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'code': code,
            'redirect_uri': self.redirect_uri,
            'state': state
        }
        
        try:
            response = requests.post(token_url, data=params, verify=False)
            response.raise_for_status()
            
            token_data = response.json()
            self.log_message(f"🔍 네이버 API 응답: {json.dumps(token_data, ensure_ascii=False, indent=2)}")
            
            if 'access_token' in token_data:
                self.access_token = token_data['access_token']
                self.refresh_token = token_data.get('refresh_token')
                expires_in = int(token_data.get('expires_in', 3600))
                self.token_expires_at = time.time() + expires_in
                
                self.log_message(f"✅ 토큰 발급 성공! (유효 기간: {expires_in // 60}분)")
                expire_time = datetime.fromtimestamp(self.token_expires_at).strftime('%H:%M:%S')
                self.auth_status.config(text=f"인증 완료 (토큰 만료: {expire_time})", foreground="green")
                self.save_tokens()
            else:
                error_msg = token_data.get('error_description', '응답 본문 확인')
                self.log_message(f"❌ 토큰 발급 실패. 네이버 API 오류: {error_msg}")
                self.auth_status.config(text="인증 실패", foreground="red")
                
        except Exception as e:
            self.log_message(f"❌ 토큰 발급 요청 중 오류: {e}")
            self.auth_status.config(text="인증 실패", foreground="red")

    def check_token_validity(self):
        """토큰 유효성 확인"""
        if not self.access_token:
            self.log_message("🚨 액세스 토큰이 없습니다. 로그인을 먼저 해주세요.")
            return False
        
        if self.token_expires_at < time.time() + 300:
            return self.refresh_access_token()
            
        return True

    def refresh_access_token(self):
        """리프레시 토큰을 사용하여 액세스 토큰 갱신"""
        if not self.refresh_token:
            self.log_message("🚨 리프레시 토큰이 없어 액세스 토큰 갱신 불가. 재로그인이 필요합니다.")
            return False

        self.log_message("♻️ 액세스 토큰 만료. 리프레시 토큰으로 갱신 시도 중...")
        
        token_url = "https://nid.naver.com/oauth2.0/token"
        params = {
            'grant_type': 'refresh_token',
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'refresh_token': self.refresh_token
        }
        
        try:
            response = requests.post(token_url, data=params, verify=False)
            response.raise_for_status()
            token_data = response.json()
            
            if 'access_token' in token_data:
                self.access_token = token_data['access_token']
                expires_in = int(token_data.get('expires_in', 3600))
                self.token_expires_at = time.time() + expires_in
                
                if token_data.get('refresh_token'):
                    self.refresh_token = token_data['refresh_token']
                
                self.log_message(f"✅ 토큰 갱신 성공! (유효 기간: {expires_in // 60}분)")
                expire_time = datetime.fromtimestamp(self.token_expires_at).strftime('%H:%M:%S')
                self.auth_status.config(text=f"토큰 갱신 완료 (만료: {expire_time})", foreground="orange")
                self.save_tokens()
                return True
            else:
                self.log_message(f"❌ 토큰 갱신 실패. 응답: {token_data}")
                return False
                
        except Exception as e:
            self.log_message(f"❌ 토큰 갱신 요청 중 오류: {e}")
            return False

    def save_tokens(self):
        """토큰 정보를 파일에 저장"""
        token_data = {
            'access_token': self.access_token,
            'refresh_token': self.refresh_token,
            'token_expires_at': self.token_expires_at,
        }
        try:
            with open(TOKEN_FILE, 'w', encoding='utf-8') as f:
                json.dump(token_data, f, indent=4)
            self.log_message(f"💾 토큰 정보가 '{TOKEN_FILE}' 파일에 저장되었습니다.")
        except Exception as e:
            self.log_message(f"❌ 토큰 저장 오류: {e}")

    def load_saved_token(self):
        """저장된 토큰 로드"""
        try:
            if os.path.exists(TOKEN_FILE):
                with open(TOKEN_FILE, 'r', encoding='utf-8') as f:
                    token_data = json.load(f)
                    self.access_token = token_data.get('access_token')
                    self.refresh_token = token_data.get('refresh_token')
                    self.token_expires_at = token_data.get('token_expires_at', 0)

                if self.access_token:
                    if self.token_expires_at > time.time() + 300:
                        expire_time = datetime.fromtimestamp(self.token_expires_at).strftime('%H:%M:%S')
                        self.auth_status.config(text=f"토큰 로드됨 (만료: {expire_time})", foreground="blue")
                        self.log_message("📁 유효한 토큰을 로드했습니다.")
                        return True
                    elif self.refresh_token:
                        self.log_message("📁 토큰이 만료되었거나 곧 만료됩니다. 자동 갱신을 시도합니다.")
                        return self.refresh_access_token()
                
                self.log_message("🚨 저장된 토큰이 만료되었거나 불완전합니다. 재로그인이 필요합니다.")
                return False
                
        except Exception as e:
            self.log_message(f"❌ 토큰 로드 중 오류: {e}")
        return False

    def create_html_content(self, subject, content, image_path=None, image_url=None):
        """완전한 HTML 콘텐츠 생성 (v4.1 개선)"""
        
        # 기본 HTML 구조
        html_content = f"""
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{subject}</title>
    <style>
        body {{
            font-family: 'Malgun Gothic', Arial, sans-serif;
            line-height: 1.6;
            margin: 0;
            padding: 20px;
            background-color: #f9f9f9;
        }}
        .container {{
            max-width: 800px;
            margin: 0 auto;
            background-color: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .title {{
            font-size: 24px;
            font-weight: bold;
            color: #333;
            text-align: center;
            margin-bottom: 30px;
            border-bottom: 2px solid #4CAF50;
            padding-bottom: 15px;
        }}
        .content {{
            font-size: 16px;
            color: #555;
            text-align: center;
            margin-bottom: 30px;
        }}
        .image-container {{
            text-align: center;
            margin: 30px 0;
        }}
        .image-container img {{
            max-width: 100%;
            height: auto;
            border-radius: 8px;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        }}
        .image-link {{
            display: inline-block;
            margin-top: 10px;
            padding: 10px 20px;
            background-color: #4CAF50;
            color: white;
            text-decoration: none;
            border-radius: 5px;
            font-weight: bold;
            transition: background-color 0.3s;
        }}
        .image-link:hover {{
            background-color: #45a049;
        }}
        .footer {{
            text-align: center;
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #eee;
            color: #888;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1 class="title">{subject}</h1>
        <div class="content">
            {content}
        </div>
"""
        
        # 이미지 섹션 추가
        if image_path and os.path.exists(image_path):
            image_filename = os.path.basename(image_path)
            html_content += f"""
        <div class="image-container">
            <img src="{image_filename}" alt="{subject}" />
"""
            
            # 이미지 URL 링크 추가 (CSV에서 URL이 있는 경우)
            if image_url:
                html_content += f"""
            <br>
            <a href="{image_url}" target="_blank" class="image-link">🔗 이미지 원본 보기</a>
"""
            else:
                html_content += f"""
            <br>
            <a href="#" class="image-link">📷 이미지 첨부됨</a>
"""
            
            html_content += """
        </div>
"""
        
        # 푸터 추가
        html_content += f"""
        <div class="footer">
            <p>네이버 카페 자동화 프로그램 v4.1로 작성됨</p>
            <p>작성 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    </div>
</body>
</html>
"""
        
        return html_content

    def write_cafe_post(self, subject, content, image_path=None, image_url=None):
        """네이버 카페 게시글 작성 (v4.1 HTML 개선)"""
        
        # 토큰 유효성 확인
        if not self.check_token_validity():
            self.log_message("🚨 토큰 만료 또는 갱신 실패")
            return None

        # 완전한 HTML 콘텐츠 생성
        html_content = self.create_html_content(subject, content, image_path, image_url)
        
        # 올바른 API 엔드포인트 (공식 문서 기반)
        club_id = self.cafe_id_var.get()
        menu_id = self.menu_id_var.get()
        url = f"https://openapi.naver.com/v1/cafe/{club_id}/menu/{menu_id}/articles"
        
        self.log_message(f"🔗 게시글 작성 URL: {url}")
        
        headers = {
            'Authorization': f'Bearer {self.access_token}'
        }
        
        # multipart 요청으로 통일 (이미지가 있든 없든)
        data = {
            'subject': subject,
            'content': html_content
        }
        
        files = None
        if image_path and os.path.exists(image_path):
            self.log_message(f"📷 이미지 첨부: {os.path.basename(image_path)}")
            try:
                files = {'image': (os.path.basename(image_path), open(image_path, 'rb'), 'image/jpeg')}
            except Exception as e:
                self.log_message(f"❌ 이미지 파일 열기 오류: {e}")
                files = None
        
        try:
            # multipart 요청 전송
            response = requests.post(url, headers=headers, data=data, files=files, verify=False)
            
            self.log_message(f"📝 등록 상태: {response.status_code}")
            self.log_message(f"📝 응답: {response.text}")

            if response.status_code == 200:
                try:
                    result = response.json()
                    self.log_message("✅ 게시글 작성 성공!")
                    return result
                except:
                    self.log_message("✅ 게시글 작성 성공! (JSON 파싱 불가)")
                    return {"success": True}
            else:
                self.log_message(f"❌ 게시글 작성 실패: {response.status_code}")
                return None
                
        except Exception as e:
            self.log_message(f"❌ 게시글 작성 중 오류: {e}")
            return None
        finally:
            # 이미지 파일 닫기
            if files:
                try:
                    files['image'][1].close()
                except:
                    pass

    def select_image_file(self):
        """이미지 파일 선택"""
        file_path = filedialog.askopenfilename(
            title="이미지 파일 선택",
            filetypes=[
                ("이미지 파일", "*.jpg *.jpeg *.png *.gif *.bmp"),
                ("모든 파일", "*.*")
            ]
        )
        if file_path:
            self.image_path_var.set(os.path.normpath(file_path))
            self.log_message(f"📷 이미지 파일 선택: {os.path.basename(file_path)}")
            
    def select_csv(self):
        """CSV 파일 선택"""
        file_path = filedialog.askopenfilename(
            title="CSV 파일 선택",
            filetypes=[("CSV 파일", "*.csv")]
        )
        if file_path:
            self.csv_path_var.set(os.path.normpath(file_path))
            self.log_message(f"📄 CSV 파일 선택: {os.path.basename(file_path)}")
            
    def select_image_folder(self):
        """이미지 폴더 선택 (CSV 자동화용)"""
        folder_path = filedialog.askdirectory(title="이미지 폴더 선택")
        if folder_path:
            self.image_folder_var.set(os.path.normpath(folder_path))
            # 폴더 내 이미지 파일 개수 확인
            image_files = [f for f in os.listdir(folder_path) 
                          if f.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp'))]
            self.log_message(f"📁 이미지 폴더 선택: {os.path.basename(folder_path)} (이미지 {len(image_files)}개)")
            
    def create_csv_sample(self):
        """CSV 샘플 파일 생성"""
        sample_data = [
            ["제목", "내용", "이미지경로", "이미지URL"],
            ["첫 번째 게시글", "안녕하세요! 네이버 카페 API v4.1 테스트입니다.", "image1.jpg", "https://example.com/image1.jpg"],
            ["이미지가 있는 게시글", "이미지와 함께 업로드되는 게시글입니다.", "image2.jpg", "https://example.com/image2.jpg"],
        ]
        
        file_path = filedialog.asksaveasfilename(
            title="CSV 샘플 저장",
            defaultextension=".csv",
            filetypes=[("CSV 파일", "*.csv")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                    writer = csv.writer(f)
                    writer.writerows(sample_data)
                self.log_message(f"📄 CSV 샘플 파일 생성: {os.path.basename(file_path)}")
                messagebox.showinfo("완료", f"CSV 샘플 파일이 생성되었습니다.\n\n경로: {file_path}")
            except Exception as e:
                self.log_message(f"❌ CSV 생성 오류: {e}")
                
    def post_single_article(self):
        """단일 게시글 작성"""
        if not self.check_token_validity():
            messagebox.showerror("오류", "액세스 토큰이 유효하지 않습니다. 로그인을 다시 해주세요.")
            return
            
        def post_article():
            self.single_post_btn.config(state="disabled")
            try:
                self.log_message("📝 단일 게시글 작성을 시작합니다...")
                
                subject = self.title_var.get()
                content = self.content_text.get("1.0", tk.END).strip()
                image_path = self.image_path_var.get().strip() if self.image_path_var.get().strip() else None
                
                result = self.write_cafe_post(subject, content, image_path)
                
                if result:
                    self.log_message("✅ 단일 게시글 작성 성공!")
                else:
                    self.log_message("❌ 단일 게시글 작성 실패")
                        
            except Exception as e:
                self.log_message(f"❌ 처리 중 예외 발생: {e}")
            finally:
                self.single_post_btn.config(state="normal")
                
        threading.Thread(target=post_article, daemon=True).start()

    def run_csv_automation(self):
        """CSV 파일 기반 자동화 실행 (v4.1 개선)"""
        if not self.check_token_validity():
            messagebox.showerror("오류", "액세스 토큰이 유효하지 않습니다. 로그인을 다시 해주세요.")
            return

        csv_path = self.csv_path_var.get()
        if not csv_path or not os.path.exists(csv_path):
            messagebox.showerror("오류", "CSV 파일을 선택하거나 경로가 올바른지 확인해주세요.")
            return
            
        def csv_automation():
            self.csv_automation_btn.config(state="disabled")
            success_count = 0
            total_posts = 0
            
            try:
                self.log_message("🚀 CSV 자동화를 시작합니다...")
                
                # CSV 파일 읽기 (다양한 인코딩 시도)
                encodings = ['utf-8-sig', 'utf-8', 'cp949', 'euc-kr']
                posts = None
                
                for encoding in encodings:
                    try:
                        with open(csv_path, 'r', encoding=encoding) as f:
                            reader = csv.DictReader(f)
                            posts = list(reader)
                        self.log_message(f"✅ CSV 파일 읽기 성공 (인코딩: {encoding})")
                        break
                    except UnicodeDecodeError:
                        continue
                
                if posts is None:
                    raise Exception("CSV 파일을 읽을 수 없습니다.")
                
                total_posts = len(posts)
                self.log_message(f"📊 총 {total_posts}개의 게시글을 처리합니다.")
                
                for i, post in enumerate(posts, 1):
                    if not self.check_token_validity():
                        self.log_message("🚨 토큰 갱신 실패로 작업을 중단합니다.")
                        break
                        
                    try:
                        # CSV 컬럼 매핑 (다양한 컬럼명 지원)
                        subject = self.normalize_text(post.get('제목') or post.get('subject') or f'자동화 게시글 {i}')
                        content = self.normalize_text(post.get('내용') or post.get('body_html') or '')
                        image_filename = (post.get('이미지경로') or post.get('image_file') or '').strip()
                        image_url = (post.get('이미지URL') or post.get('image_url') or '').strip()
                        
                        # 이미지 파일 경로 처리
                        image_path = None
                        if image_filename:
                            # 이미지 폴더가 설정된 경우
                            if self.image_folder_var.get():
                                folder_path = self.image_folder_var.get()
                                image_path = os.path.join(folder_path, image_filename)
                                if not os.path.exists(image_path):
                                    self.log_message(f"⚠️ 이미지 파일 없음: {image_filename}")
                                    image_path = None
                            else:
                                # 절대 경로인 경우
                                if os.path.isabs(image_filename) and os.path.exists(image_filename):
                                    image_path = image_filename
                                else:
                                    self.log_message(f"⚠️ 이미지 폴더가 설정되지 않았습니다: {image_filename}")
                                    image_path = None
                        
                        self.log_message(f"📝 [{i}/{total_posts}] 게시글 작성 중: {subject}")
                        if image_path:
                            self.log_message(f"📷 이미지 첨부: {os.path.basename(image_path)}")
                        if image_url:
                            self.log_message(f"🔗 이미지 URL: {image_url}")
                        
                        result = self.write_cafe_post(subject, content, image_path, image_url)
                        
                        if result:
                            success_count += 1
                            self.log_message(f"✅ [{i}/{total_posts}] 성공")
                        else:
                            self.log_message(f"❌ [{i}/{total_posts}] 실패")
                            
                        # 게시글 간 간격
                        if i < total_posts:
                            delay = 10
                            self.log_message(f"⏸️ {delay}초 대기... (스팸 방지)")
                            time.sleep(delay)
                            
                    except Exception as e:
                        self.log_message(f"❌ [{i}/{total_posts}] 처리 중 예외 발생: {e}")
                        time.sleep(1)
                
                self.log_message(f"🎉 자동화 완료! 성공: {success_count}/{total_posts}")
                
            except Exception as e:
                self.log_message(f"❌ CSV 파일 처리 중 예외 발생: {e}")
            finally:
                self.csv_automation_btn.config(state="normal")
                
        threading.Thread(target=csv_automation, daemon=True).start()
        
    def run(self):
        """프로그램 실행"""
        # 저장된 토큰 로드 시도
        self.load_saved_token()
        
        # GUI 실행
        self.root.mainloop()

if __name__ == "__main__":
    app = NaverCafeAutomation()
    app.run()
