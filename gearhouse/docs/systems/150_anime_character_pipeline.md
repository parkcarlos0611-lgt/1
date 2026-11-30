# 150 · 애니풍 캐릭터 제작 경로 (모바일 3D 애니 게임 조사 + 우리 방식)

> 2026-11-30. 조사·결정 문서(모델링 없음). 148(주인공 디자인)·149(스타일 조사, S0·S1)의 후속.
> 계기: 사용자가 S1 머리(`docs/reference/protagonist/s1_head.jpg`, `tools/blender/chars/protag_head.py` + `render/live/renderer.ts`의 면 분기)를 **"전혀 받아들일 수 없다"** 고 판정. "3D 모바일 애니 게임이 캐릭터를 어떻게 만드는지 분석하고 그 방식으로 만들라"는 요청.
> 표기: **[출처]** = 아래 §7의 자료로 확인, **[관찰]** = 게임 화면을 본 일반 지식, **[추정]** = 근거 없는 판단. 이 세션의 네트워크는 vroid.com · game.watch.impress.co.jp 등 여러 사이트를 직접 열 수 없어(이름 풀이 실패), 해당 내용은 검색 결과 요약으로만 확인했다 — 실제로 쓰기 전 원문을 한 번 더 확인할 것(§6-3).

## 0. 한 줄 결론
- 애니풍 3D 캐릭터의 품질은 **얼굴 텍스처(눈·입) + 얼굴 노멀 편집 + 머리카락 덩어리 모양** 세 가지가 거의 전부를 정한다. 셋 다 "그림을 보며 손으로 다듬는 일"이고, 스크립트로 수치만 만져서는 안 된다는 것이 S1의 실패 원인이다.
- 추천 경로: **VRoid Studio(무료, pixiv) — 사용자가 데스크톱에서 주인공을 만든다 → VRM(= glTF 2.0) 내보내기 → 에이전트가 블렌더 스크립트로 정리(가려진 면 삭제, 머리카락 줄이기, 얼굴 노멀, LOD, 팔레트) → 우리 캐릭터 패키지로 굽기 → 렌더러에 MToon의 핵심만(2톤 경계·그늘색) 이식.**
- 이 경로에서 사람(사용자)은 "모양과 얼굴"을, 에이전트는 "파이프라인·셰이더·최적화"를 맡는다. 손 모델링 경험이 필요 없다.
- 면(facet) 결은 VRoid 모델 위에 그대로 덮으면 깨질 가능성이 크다[추정] → **얼굴·머리카락은 매끈 2톤, 옷만 면 5단을 시험**하는 그림 1장으로 사용자가 정한다(§5-2).

## 1. 모바일 3D 애니 게임은 캐릭터를 어떻게 만드나

### 1-1. 삼각형 예산
| 대상 | 수치 | 근거 |
|---|---|---|
| 길티기어 Xrd(콘솔 격투, 애니 3D의 기준점) | 캐릭터당 약 4만 | [출처] 149 §9의 Game Watch·Motomura 자료 |
| 모바일 일반 경험칙 | 캐주얼 1k~5k, 고사양 10k~30k / 모바일 AAA 슈터 5k~8k | [출처] hitem3d, creativebloq (경험칙이지 실측 아님) |
| VRoid로 만든 모델 예 | 약 42k~48k | [출처] Sketchfab·CGTrader 목록 |
| VRM 권장 | 5만 삼각형(제한 없음, 권장) | [출처] Virtualcast wiki |
| 원신·스타레일·우마무스메·블루 아카이브 공식 수치 | **찾지 못함** | 공개 자료 없음. 데이터마이닝 수치는 쓰지 않았다 |
- 어디에 쓰이나: VRoid 계열은 **머리카락이 삼각형의 가장 큰 몫**(어떤 모델은 약 40%), 얼굴은 표정 때문에 촘촘하다 [출처 vrm-hair-optimizer, 최적화 가이드 요약]. 몸은 옷 아래 가려진 피부를 지우면 크게 준다 [출처].
- 우리 카메라(위 3/4, 10~20 m, 폰에서 사람 30~45 px)에서는 근접(대화) 1벌 + 월드 LOD 1벌이 필요하다. 월드에서는 얼굴 표정이 안 보인다(149 §8-2에서 확인).

### 1-2. 얼굴 (애니 얼굴이 애니처럼 보이는 이유)
- **눈·눈썹·입은 그림(텍스처)** 이다. 눈은 얼굴 위의 별도 판(눈 흰자·홍채·하이라이트를 층으로)이고, 표정은 **블렌드셰이프(모양 키) + 텍스처 칸 바꾸기의 혼합**이 흔하다: 눈·전체 표정은 칸/모양 바꾸기, 입만 블렌드셰이프 [출처 polycount·Godot 포럼 실무 의견]. 애니풍은 표정 사이를 "뚝" 바꿔도 어색하지 않다 [출처].
- **코는 점이나 짧은 선**, 입은 선 하나. 얼굴 면 자체는 거의 평평하고 옆선(턱·볼)만 실루엣을 만든다 [관찰].
- **얼굴 노멀 편집이 핵심.** 실제 노멀로 빛을 받으면 코·볼 밑에 얼룩 그늘이 생긴다. 해결책:
  - 얼굴 노멀을 **구(球)에서 옮겨 오기**(블렌더 Data Transfer 수정자 + 투명 구, 머리는 따로 떼어 둠) [출처 BNPR Abnormal, Blender 매뉴얼].
  - **SDF 얼굴 그늘 맵**: 빛 각도 0~180°별 그늘 경계를 한 장의 그라디언트 텍스처에 굽고, 셰이더가 빛 각도로 문턱을 정한다. 원신이 처음 쓴 것으로 알려진 방식 [출처 커뮤니티 역분석·Hi-Fi Rush 해설 요약; 미호요 공식 자료로는 확인 못 함]. 얼굴 UV가 좌우 대칭이어야 한다 [출처 URP_Toon].
  - 정점 색 한 채널에 "밝음/그늘이 되기 쉬운 정도" 문턱을 넣어 그늘 위치를 직접 그린다(길티기어 Xrd) [출처 GDC 2015 요약].

### 1-3. 머리카락
- 애니 머리카락은 **두께가 다른 덩어리(clump)를 겹친 단단한 껍데기**가 기본, 끝에만 알파 카드를 덧대는 혼합이 흔하다 [출처 80.lv·tripo 가이드 요약]. 실사 게임의 머리카락 카드(수백 장 알파)는 애니풍에는 잘 안 쓴다 [관찰].
- 덩어리의 흐름(모서리 고리)이 머리 결을 따라야 하고, 하이라이트는 결 방향 띠(지그재그 띠가 애니 특징) [출처 stylized hair renderer 요약].
- VRoid 머리카락은 가이드 곡선을 따라 만든 덩어리가 **100개 이상**일 수 있다 → 줄이기 대상 1순위 [출처 vrm-hair-optimizer].

### 1-4. 음영·외곽선
- **툰 램프(2톤)**: 빛 값에 문턱(shading shift)과 경계 날카로움(toony)을 적용, 그늘 쪽은 그늘색(shade color, 텍스처 가능)으로 칠한다. MToon의 핵심 변수가 이것이다 [출처 UniVRM·Virtualcast MToon 문서, bevy_vrm1 구현].
- **외곽선: 뒤집은 껍데기(inverted hull)**. 각진 모서리에서 노멀이 갈라져 선이 끊기므로 **부드럽게 평균한 노멀을 정점 색(또는 UV/탄젠트)에 따로 굽고** 그 방향으로 부풀린다 [출처 smooth normal generator, 아트스테이션 블로그]. 굵기·Z 밀기는 정점 색 채널로 조절(길티기어 계열은 Xrd 이후 전부 이 방식) [출처 ASW Toonline 자료]. MToon도 월드 좌표(미터)·화면 좌표 굵기 모드가 있다 [출처].
- 얼굴 안쪽 선(눈썹·속눈썹·입)은 3D 외곽선이 아니라 **텍스처에 그린 선**이다(148 §2-3과 같다).

### 1-5. 뼈·표정
- VRM은 **휴머노이드 뼈 이름표(hips, spine, head, 팔·다리…)** 와 **표정 목록(프리셋)** 을 표준으로 정한다[출처 VRM 사양 저장소 — 원문 미확인, 세부 이름은 쓰기 전 확인]. VRoid 모델은 이것을 채운 채 나온다 [추정, VRoid가 VRM 전용 도구이므로].
- 다른 게임들(포켓몬, 동물의 숲, 드퀘 워크, 프리코네, 니노쿠니, 포켓몬 GO 아바타): 이번 조사에서 **제작 수치·기법 공개 자료를 찾지 못했다.** 공통으로 보이는 것은 큰 머리 비율, 단색에 가까운 옷 텍스처, 그림으로 된 눈, 2톤 음영 [관찰].

## 2. 우리에게 가능한 제작 경로 비교

### 2-a. VRoid Studio (pixiv, 무료)
- **라이선스**: VRoid Studio가 제공하는 메시·텍스처·프리셋(모델·옷·장신구)은 라이선스에 특별 조항이 없는 한 **개인·법인 누구나 상업적으로 쓰거나 팔 수 있다** [출처 VRoid Studio Guidelines(검색 요약)]. 내보낸 모델을 다른 소프트웨어에서 고쳐 써도 된다 [출처]. 내가 만든 모델은 내가 이용 조건(상업 이용·크레딧 등)을 정한다 [출처 Steam·App Store 설명]. **주의**: 샘플 모델·pixiv/제3자 모델은 각자 조건을 따른다 [출처]. 가이드라인은 이용약관 제11조를 가리키며, 게임 탑재를 명시한 문장은 찾지 못했다 → 출시 전 약관 원문 확인(§6-3).
- **형식**: VRM = glTF 2.0(.glb) + 확장(휴머노이드 뼈, 표정, MToon 재질, 메타·라이선스). VRM 1.0의 메타에는 `commercialUsage`·`allowRedistribution`·`avatarPermission` 칸이 있다 [출처 vrm.dev, VRoid SDK 문서] → 우리가 만든 모델에 "상업 이용 허용"으로 적어 둔다.
- **삼각형**: 만든 그대로는 4만~5만 수준[출처 예시]. 내보내기 화면에 "폴리곤 줄이기"(투명 메시 삭제 등)·"재질 줄이기"가 있다 [출처 최적화 가이드 요약]. 남는 감량은 블렌더에서: 옷 밑 피부 삭제, 머리카락 Decimate(비율 지정) [출처]. 얼굴은 표정 때문에 촘촘해 무리하게 줄이지 않는다 [출처].
- **품질**: 얼굴·눈·머리카락이 처음부터 "애니 얼굴"로 설계된 도구라, 우리가 가장 못 하는 세 가지(§0)를 사람이 슬라이더와 붓으로 해결한다. 다만 기본 결이 "VRoid 얼굴"로 알아보기 쉽다[추정] → 눈 텍스처·머리 모양을 직접 그려 개성을 낸다.
- **꾸미기**: 머리카락은 가이드 곡선으로 직접 만들 수 있고, 옷은 기본 옷의 모양 + 텍스처 편집. 헐렁한 청바지처럼 실루엣이 큰 옷은 기본 옷으로 부족할 수 있다[추정] → 그 경우 옷만 블렌더 스크립트로 부풀린다(§2-d의 잘하는 부분).
- **우리 파이프라인으로 넣기**: 지금의 `render/live/gltf.ts`는 .gltf + 정적 메시만 읽는다(스킨·모프·GLB 컨테이너·VRM 확장 없음). 두 방법:
  1. **블렌더를 거친다(추천)**: 블렌더용 VRM 애드온으로 가져오기 → 에이전트 스크립트가 정리·LOD·노멀·팔레트 → 차와 같은 우리 패키지(`render/char/charpkg.ts` 형식)에 뼈 가중치·표정 모프를 더해 굽는다. 차 파이프라인(`render/car/pkg.ts`)과 같은 결이라 렌더러가 단순하다.
  2. 게임이 .vrm을 직접 읽기: three-vrm(MIT)이 있지만 three.js 전제라 우리 자체 WebGL2 렌더러에는 맞지 않는다 [출처 three-vrm README]. 읽기 코드를 직접 쓰는 것은 가능하나 매번 무거운 원본을 내려받게 된다 → 쓰지 않는다.
- **MToon 이식**: 필요한 것은 (1) 빛 값 + 문턱(shading shift) → 단단한 경계(toony≈1), (2) 그늘색 = 밴드 0.86(149 §8-1 피부 2톤과 같은 수치) 또는 텍스처, (3) 외곽선은 우리 것(CHAR_OUTLINE 0.5) 그대로. 림 라이트·MatCap·UV 스크롤 등 나머지는 버린다. 이미 있는 `skin` 종류(23)가 사실상 이 부분집합이다.

### 2-b. 기성 애니 베이스 메시(에셋 스토어, BOOTH 등)
- 품질은 좋지만 **라이선스 위험이 가장 크다**: 상품마다 조건이 다르고(VRChat용 모델은 아바타 이용만 허용하는 경우가 흔하다[추정]), 게임 앱에 넣으면 파일이 추출될 수 있어 "재배포 금지" 조항과 부딪힐 수 있다[추정]. 제3자 모델은 각자 조건을 따르라는 VRoid 쪽 안내도 같은 취지 [출처].
- 결과물이 남의 캐릭터 얼굴이 되기 쉽고, 우리 148/149 디자인으로 바꾸려면 결국 손 모델링이 필요하다. → **쓰지 않는다**(쓴다면 "게임 탑재·수정 허용"이 명시된 상품만, 구매 기록 보관).

### 2-c. 데스크톱 블렌더 손 모델링 + 에이전트(Blender MCP)
- Blender MCP(제3자, ahujasid/blender-mcp → 패키지명 mcp-for-blender): 블렌더 안 애드온이 소켓 서버를 열고, 에이전트가 그곳에 명령을 보낸다. 블렌더 3.0+, 파이썬 3.10+ [출처]. 사용자의 데스크톱에서 블렌더를 켜 두어야 한다. 소켓으로 받은 파이썬을 그대로 실행하므로 신뢰한 도구에서만 쓴다[추정].
- 장점: 사용자가 보면서 고친다. 단점: **애니 얼굴 모델링 자체가 숙련 기술**이다. 에이전트가 MCP로 정점을 움직여도 판단은 그림 비교라 S1과 같은 문제가 남는다[추정]. 초보라면 머리 하나에 며칠~몇 주[추정].
- 쓰임: VRoid 결과의 **마무리 손질**(헐렁한 진 실루엣, 머리카락 덩어리 몇 개)에는 좋다.

### 2-d. 지금의 스크립트 방식 개선
- 필요한 것: 손으로 그린 수준의 눈 텍스처, 구 노멀 얼굴, 결을 따르는 머리카락 덩어리 수십 개, 얼굴 옆선의 미세한 곡률 — 모두 "보며 고치는" 일이라 숫자 조절로 수렴시키기 어렵다. S1이 이미 그 한계를 보였다.
- 결론: **얼굴·머리카락에는 비현실적.** 대신 잘하는 일 — 소품(헬멧·열쇠·무전기), 옷 부풀리기, 노멀 옮기기·LOD·팔레트 칠 같은 **기계적 후처리** — 에 쓴다.

### 2-e. 비교
| 경로 | 얼굴 품질 | 비용(사람) | 비용(에이전트) | 라이선스 위험 | 면·밴드 결과 맞추기 | 간판 UI 초상 |
|---|---|---|---|---|---|---|
| a. VRoid | **높음** | 사용자 반나절~하루 | 중간(파이프라인 1회 구축 후 재사용) | 낮음(자작, 약관 원문 확인 필요) | 셰이더 이식 + 후처리로 맞춤 | 같은 모델 렌더로 바로 |
| b. 기성 베이스 | 높음 | 낮음 | 중간 | **높음** | 같음 | 같음 |
| c. 손 모델링+MCP | 사용자 실력에 달림 | **큼** | 낮음 | 없음 | 처음부터 맞게 가능 | 같음 |
| d. 스크립트 | **낮음**(S1) | 없음 | 큼(반복) | 없음 | 맞음 | 약함 |

## 3. 추천: a(VRoid) + d(스크립트 후처리), 필요할 때만 c로 손질

### 3-1. 단계 계획 (누가 무엇을)
| 단계 | 누구 | 내용 | 결과물 |
|---|---|---|---|
| V0 | 사용자 | VRoid Studio 설치(Steam 또는 공식, 무료, Windows/Mac) | — |
| V1 | 사용자 | 남성 기본형으로 주인공 제작(§3-2 목록). 저장 파일(.vroid)도 보관 | `.vroid` + `.vrm` |
| V2 | 사용자 | VRM 1.0으로 내보내기: 폴리곤 줄이기(투명 메시 삭제) 켜기, 재질 줄이기, 텍스처 묶음 2048. 메타의 상업 이용 = 허용, 작성자 = 우리 | `protag.vrm` 1개를 에이전트에게 전달(저장소 밖 업로드 또는 지정 폴더) |
| V3 | 에이전트 | 블렌더 스크립트 `tools/blender/chars/vrm_import.py`(가칭): 가져오기 → 메시별 삼각형 표 → 옷 밑 피부 삭제 → 머리카락 Decimate → 근접·월드 2벌 LOD → 얼굴 구 노멀(머리 분리) → 외곽선용 평균 노멀을 정점 색에 → 팔레트 맞춤 → 우리 패키지로 굽기(뼈 가중치·표정 모프 포함) | `render/char/protag/` 패키지 |
| V4 | 에이전트 | `charpkg.ts`에 뼈·가중치·모프 읽기, 렌더러에 스키닝 + MToon 부분집합(§2-a), 표정 프리셋 → 우리 표정(무표정·웃음·화남·놀람·깜빡임·말하기) 대응 | 시험 통과 |
| V5 | 에이전트 | 그림 **1장**: S1 시트와 같은 배치(근접 4표정 정면·3/4·옆 + 월드 차 옆). 음영 두 안(전부 매끈 2톤 / 옷만 면 5단) 나란히 | `docs/reference/protagonist/v5_*.jpg` |
| V6 | 사용자 | 판정. 얼굴·머리 문제는 **VRoid에서 직접 고쳐 다시 내보내기**(스크립트는 같은 파일로 다시 돈다), 실루엣 문제는 c(MCP 손질) 또는 스크립트 | — |
- 예산(제안, [추정]): 근접(대화·차고) 8k~12k 삼각형 — 한 화면에 한 명이라 VRoid 얼굴 밀도를 지킨다. 월드 1.5k~3k(149 §5-1과 같은 범위), 표정 모프 없음·텍스처 칸만. 이 수치는 V3의 삼각형 표를 보고 다시 정한다.

### 3-2. 사용자가 VRoid에서 만들 것 (148/149 결정 그대로)
- 남성, 19세, 약 6등신(VRoid 키·머리 크기 슬라이더로 머리를 키운다).
- 머리카락: **세운 검은 뾰족 머리**(앞머리는 이마를 덮고 가운데서 갈라짐, 정수리는 위·바깥·뒤로 흩어진 덤불 — S1의 "왕관" 문제를 피함). 색은 `#1c2230`(푸른 검정) 계열, 하이라이트는 결 방향 띠.
- 눈: 큰 갈색 홍채, 굵은 윗속눈썹, 흰 점 하이라이트. 눈썹 짧게. 코는 작게(그늘 하나), 입은 선.
- 옷: 흰 반팔 티(`#f3eee4` 종이색), 헐렁한 파란 진(`#5b7fb0`, 밑단 접힘), 흰 스니커. 90년대 거리 느낌. 로고·작은 무늬 없음(149 §1-1).
- 피부 `#f1c9a5`. 색은 148 §4 팔레트 값을 VRoid 색 선택기에 직접 넣는다.
- 표정: VRoid 기본 표정을 쓰되 웃음·화남·놀람이 사용자 그림(`user_style_ref.png`)의 4칸과 닮게 조절.
- 참고 그림: `docs/reference/protagonist/user_style_ref.png` 왼쪽 인물을 옆에 띄워 두고 만든다.

### 3-3. 게임 전체 결과 맞추기
- **셰이더**: 캐릭터는 MToon 부분집합 = 우리 `skin` 2톤(1 / 0.86, 문턱 0.15)을 얼굴·피부·머리카락에. 옷은 V5 판정에 따라 2톤 또는 면 5단(0.78~1.0). 차는 3톤 밴드 그대로 → 명도 폭이 같아 한 화면에서 어울린다(149 S0에서 확인된 점).
- **외곽선**: 차와 같은 방식, 몫 0.5. 각진 곳 끊김은 V3에서 굽는 평균 노멀로 해결. 얼굴 안쪽 선은 텍스처.
- **팔레트**: 148 §4 값만 쓴다. VRoid 텍스처의 그라디언트·작은 무늬는 V3 스크립트가 평탄화(재질당 단색 + 큰 배색만)하는 선택지를 둔다.
- **간판 UI**: 대화 초상은 같은 모델을 앞쪽 빛으로 렌더해 굽는다(149 §8-2 (4)). 주색 `#e0401c`는 캐릭터에 한 곳 이하(나중의 캡 소품).

## 4. 위험과 대책
| 위험 | 대책 |
|---|---|
| VRoid 얼굴이 "흔한 VRoid 얼굴"로 보임[추정] | 눈 텍스처를 직접 그리기(VRoid 안 붓), 머리 모양 개성. V5에서 판정 |
| 면(facet) 결과 VRoid의 매끈한 모양이 안 맞음[추정] | V5에서 두 안 비교. 안 맞으면 캐릭터는 2톤으로 결정(차와의 명도 폭은 유지) |
| 감량 후 머리카락 모양 깨짐 | Decimate 비율을 덩어리별로, 깨지면 VRoid에서 덩어리 수 자체를 줄여 다시 내보내기 |
| 스키닝·모프가 렌더러에 처음 들어옴(작업량) | 뼈는 VRM 휴머노이드 중 필요한 것만(118 운전자 뼈와 대응), 모프는 표정 6개만 |
| 약관 해석 | 출시 전에 약관 원문(제11조)과 가이드라인을 직접 확인·저장. 샘플 모델·제3자 아이템 쓰지 않기 |
| 이 작업 환경에 블렌더 실행 파일 없음 | S1과 같은 환경(`python3.13` bpy 모듈)에서 돌림. VRM 애드온을 bpy 모듈에 설치할 수 있는지 V3 첫 단계에서 확인[추정: 안 되면 사용자 데스크톱 블렌더 + MCP로 V3 실행] |

## 5. 사용자가 정할 것
1. 경로: **a(VRoid) 추천** / c(손 모델링) / 다른 방법.
2. V5 음영: 캐릭터 전부 매끈 2톤 / 옷만 면 5단 (그림 1장 보고).
3. 근접 예산 8k~12k 수용 여부(149의 근접 3,000보다 크다 — 얼굴 밀도 때문).
4. S1 스크립트 머리(`protag_head.py`)는 폐기하고, 셰이더 분기(S0)·로더·표정 칸 구조만 재사용하는 것에 동의하는지.

## 6. 남은 확인
1. VRoid 내보내기 화면의 감량 항목 이름·효과(검색 요약만 확인).
2. VRM 1.0 표정 프리셋·휴머노이드 뼈 이름(사양 원문 미확인).
3. VRoid 이용약관 제11조 원문, 게임 탑재 문구 — 이 세션에서는 vroid.com 접속 불가. 세션 네트워크 설정에서 허용하거나 사용자가 직접 확인.

## 7. 출처
- VRoid 라이선스: https://vroid.com/en/studio/guidelines , https://store.steampowered.com/app/1486350/VRoid_Studio/ , https://apps.apple.com/ph/app/id6449727674 , https://developer.vroid.com/en/guidelines/conditions_of_use.html
- VRM 메타·라이선스 칸: https://vrm.dev/en/vrm/vrm_meta , https://vrm.dev/en/vrm/meta/license/ , https://developer.vroid.com/en/sdk/docs/0.5.2/Pixiv.VroidSdk.Api.DataModel.CharacterLicenseVRM10.html , 사양 저장소 https://github.com/vrm-c/vrm-specification
- VRoid 삼각형·감량: https://knbyo.neocities.org/posts/vroid-vrchat-optimisation-guide , https://jayo-exe.itch.io/vrm-hair-optimizer-for-vnyan , https://tips.clip-studio.com/en-us/articles/9053 , https://wiki.virtualcast.jp/wiki/en/tips/faq/basic_rule_of_vrm_polygon , https://sketchfab.com/3d-models/marie-ninja-armor-b9e8b50c9ea342ce8e9daa83ecaf6021 , https://www.cgtrader.com/3d-models/character/other/vroid-3d-2-anime-twin-character
- 모바일 삼각형 경험칙: https://www.hitem3d.ai/ai-faq/what-are-the-industry-thresholds-for-polygon-counts-in-mobile-games , https://www.creativebloq.com/3d/how-to-build-quality-3d-characters-within-the-constraints-of-mobile-game-fidelity
- MToon: https://dwango.github.io/en/vrm/univrm/shaders/mtoon , https://wiki.virtualcast.jp/wiki/en/unity/shader/mtoonreference , https://docs.rs/crate/bevy_vrm1/0.4.0/source/src/vrm/mtoon_fragment.wgsl
- three-vrm(MIT, three.js 전제): https://github.com/pixiv/three-vrm/ , https://www.npmjs.com/package/@pixiv/three-vrm
- 얼굴 그늘(SDF·구 노멀): https://github.com/ChiliMilk/URP_Toon , https://sydianandrewchen.github.io/projects/3-stylized-facial-shadow-workflow , https://www.github.com/xcupsilon/unreal-genshin-character-shader , https://80.lv/articles/the-making-of-hi-fi-rush-s-3d-toon-rendering-style , https://bnpr.gitbook.io/bnpr/shaders/toon-shading-nbpr-abnormal-normal-sphering , https://docs.blender.org/manual/en/4.3/modeling/modifiers/modify/data_transfer.html , https://80.lv/articles/get-clean-normals-for-stylized-shading-with-this-free-blender-tool
- 길티기어 Xrd·외곽선: https://gdcvault.com/play/1022031/GuiltyGearXrd-s-Art-Style-The , https://www.ggxrd.com/Motomura_Junya_GuiltyGearXrd.pdf , https://docswell.com/s/ASW_Academy/5LVY67-GG-Toonline-Eng , https://zerychen.github.io/doc/smooth-normal-generator.pdf , https://duncanreadle.artstation.com/blog , https://bnpr.gitbook.io/bnpr/outline/inverse-hull-method
- 표정(텍스처 칸 대 블렌드셰이프): https://polycount.com/discussion/comment/2658862 , https://polycount.com/discussion/comment/2658311 , https://forum.godotengine.org/t/managing-3d-characters-facial-expressions-from-blender-to-godot/130242
- 머리카락: https://80.lv/articles/a-closer-look-at-hairstyle-modeling-for-an-anime-like-3d-character , https://www.tripo3d.ai/blog/explore/smart-mesh-topology-for-stylized-hair-clumps , https://typeset.io/pdf/a-stylized-cartoon-hair-renderer-3pcum8guf3.pdf , https://arxiv.org/html/2509.21114v1
- Blender MCP: https://github.com/ahujasid/blender-mcp , https://pypi.org/project/blender-mcp
- 우마무스메 3D 모델 제작 강연 기사(본문 미확인, 접속 불가): https://game.watch.impress.co.jp/docs/news/1366154.html
