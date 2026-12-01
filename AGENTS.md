# sonagi-playgrounds — code (WASM · JupyterLite)

- **공개 표면:** https://code.sonagi.space (Workers `sonagi-pages-router` → Pages `sonagi-code`)
- **Plane:** `PLAY`
- **저장소 이름:** `sonagi-playgrounds` (레거시 이름, 제품명은 code)

## 역할

브라우저에서 바로 실행되는 코드 실습장이다. JupyterLite(WebAssembly Python)와 정규화된 예제를 제공한다.
읽고 실행하는 공간이며, 웹에서 원본 저장소에 커밋하는 기능은 두지 않는다.

- `examples/`: 독립 `package.json`을 가진 예제. JupyterLite 콘텐츠의 원천.
- `src/index.ts`: CodeSandbox 연동용 Worker API (`/sandbox`, `/healthz`).
- `dist/`: JupyterLite 빌드 산출물. git에 올리지 않는다.
- `scripts/publish-code.sh`: 빌드 후 `sonagi-code` Pages 프로젝트로 배포.

## 이름 규칙

`lab.sonagi.space`는 내부 서비스(`*.lab.sonagi.space`)용 이름이다. 이 저장소의 공개 주소로 쓰지 않는다.
GitHub Pages(`mindulle.github.io/sonagi-playgrounds`)는 Pages 이전이 검증될 때까지 백업으로 둔다.
저장소/Pages 프로젝트 이름을 `sonagi-code`로 바꾸는 일은 OPS 리네임 이슈에서 다룬다.
