# LikeLion 이력서 번역기

## 배포 방법 (10분, 전부 웹에서 클릭만)

---

### STEP 1 — GitHub에 올리기

1. **[github.com](https://github.com)** → 회원가입 또는 로그인
2. 오른쪽 위 **+** → **New repository**
3. Repository name: `likelion-resume-translator`
4. **Create repository** 클릭
5. 페이지 중간 **"uploading an existing file"** 클릭
6. 이 폴더 안의 **모든 파일과 폴더**를 드래그 앤 드롭:
   ```
   api/
     translate.py
   public/
     index.html
     fonts/
       NanumGothic.ttf
       NanumGothicBold.ttf
   requirements.txt
   vercel.json
   ```
7. **Commit changes** 클릭

---

### STEP 2 — Vercel에 배포

1. **[vercel.com](https://vercel.com)** → **GitHub 계정으로 무료 가입**
2. **Add New → Project** 클릭
3. GitHub에서 `likelion-resume-translator` 선택 → **Import**
4. 설정 건드릴 것 없이 그냥 **Deploy** 클릭
5. ☕ 2~3분 기다리면 완료!

배포 완료되면 이런 URL이 생깁니다:
```
https://likelion-resume-translator.vercel.app
```

---

### STEP 3 — 팀원에게 URL 공유

그냥 URL 복사해서 카톡/슬랙으로 보내면 끝.
팀원들은 설치 없이 브라우저에서 바로 사용 가능.

---

## Gemini API 키 발급 (무료, 2분)

1. **[aistudio.google.com/apikey](https://aistudio.google.com/apikey)** 접속
2. Google 계정 로그인
3. **Create API Key** 클릭
4. `AIza...` 키 복사해서 사이트에 입력

완전 무료 · 신용카드 불필요 · 하루 1,500회
