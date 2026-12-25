# sonagi-code — code (WASM · JupyterLite)

> **Retirement notice (2026-12-25, Item 184)** — The `code.sonagi.space` custom domain (Cloudflare Pages) is retired (410 Gone) in favor of the owner-only private IDE `https://ide.sonagi.space` (Cloudflare Access Google IdP + 2nd-layer code-server auth). This GitHub repository (`mindulle/sonagi-code`) remains **public and unarchived** to preserve StackBlitz/CodeSandbox and GitHub Pages (`https://mindulle.github.io/sonagi-code`) academic example links.
>
> **퇴역 안내 (2026-12-25, Item 184)** — `code.sonagi.space` 공개 도메인은 퇴역(410 Gone)했고, 실행형 IDE는 소유자 전용 `https://ide.sonagi.space`(Cloudflare Access)로 대체했다. 이 GitHub 저장소(`mindulle/sonagi-code`)는 StackBlitz/CodeSandbox와 GitHub Pages(`https://mindulle.github.io/sonagi-code`) Academic 예제 링크 보존을 위해 **공개·비아카이브** 상태로 유지한다.

- **공개 저장소·예제:** `mindulle/sonagi-code` (StackBlitz/CodeSandbox·GitHub Pages)
- **퇴역 도메인:** `code.sonagi.space` (410 Gone, Cloudflare Pages custom domain/DNS 퇴역)
- **격리 IDE:** `https://ide.sonagi.space` (비공개·Cloudflare Access)
- **Plane:** `PLAY`
- **저장소 이름:** `sonagi-code` (구 `sonagi-playgrounds`)

## 역할

브라우저에서 바로 실행되는 코드 실습장이다. JupyterLite(WebAssembly Python)와 정규화된 예제를 제공한다.
읽고 실행하는 공간이며, 웹에서 원본 저장소에 커밋하는 기능은 두지 않는다.

- `examples/`: 독립 `package.json`을 가진 예제. JupyterLite 콘텐츠의 원천.
- `src/index.ts`: CodeSandbox 연동용 Worker API (`/sandbox`, `/healthz`).
- `dist/`: JupyterLite 빌드 산출물. git에 올리지 않는다.
- `scripts/publish-code.sh`: 빌드 후 `sonagi-code` Pages 프로젝트로 배포.

## 이름 규칙

`lab.sonagi.space`는 내부 서비스(`*.lab.sonagi.space`)용 이름이다. 이 저장소의 공개 주소로 쓰지 않는다.
GitHub Pages(`mindulle.github.io/sonagi-code`)는 Academic 예제 링크 보존을 위해 유지한다.
저장소와 Pages 프로젝트 이름은 `sonagi-code`다.
