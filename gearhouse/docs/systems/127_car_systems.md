# 127. 차 공통 시스템 (부품 떼기 자국, 크롬, 휠 크기, 램프, 계기 조명, 여닫는 패널, 미러·로고 자리)

> 2026-11-29. 모든 차에 같이 쓰는 구조·렌더링·UI 시스템. 차체 모양은 다루지 않는다(모양은 각 차의 담당).

## 6. 여닫는 패널 (문·보닛·트렁크) — 먼저 정한 인터페이스

모양 담당이 N33·크렘린의 문·보닛·트렁크 메시를 내보낼 때 아래 형식을 따른다. 형식은 `render/car/hinge.ts`의 `PanelHinge`다.

```ts
export type PanelKind = 'door' | 'bonnet' | 'boot' | 'hatch';
export interface PanelHinge {
  id: string;                 // 'doorL', 'doorR', 'bonnet', 'boot', 'hatch' (차 안에서 유일)
  kind: PanelKind;
  parts: readonly string[];   // 같이 도는 메시 부품 이름(Mesh.names): 외판, 유리, 도어 카드, 손잡이
  side?: 1 | -1;              // 양쪽 문이 한 부품('door')을 같이 쓸 때 y>0(왼쪽)=1, y<0=-1
  axis: readonly [V, V];      // 힌지 선 위의 두 점(mm, 메시 축: x 코에서 뒤로, y 왼쪽, z 위)
  open: number;               // 다 열었을 때 각도(도, a→b 축의 오른손 법칙; 부호가 여는 방향)
  shut?: number;              // 닫힌 각도(기본 0)
  shutParts?: readonly string[]; // 모델이 직접 만든 문 끝면(shut face) 부품. 없으면 시스템이 만든다
  bay?: number;               // 뚜껑 아래 바닥 깊이(mm). 빈 구멍이 안 보이게 어둡게 그린다
}
```

- 메시에는 `Mesh.hinges`로 붙인다. 각 패널은 메시에서 **따로 이름 붙은 부품**이어야 한다(예: `doorL`, `doorGlassL`, `doorCardL`).
- 축 두 점의 순서가 여는 방향을 정한다. 왼쪽 문(앞 힌지): 아래→위 축이면 `open`은 양수(바깥으로).
- 기본 여는 각: 문 65°, 보닛 55°, 트렁크 60°, 해치 75° (`PANEL_TRAVEL`).
