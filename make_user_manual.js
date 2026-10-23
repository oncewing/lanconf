const {
  Document, Packer, Paragraph, TextRun, HeadingLevel,
  Table, TableRow, TableCell, WidthType, ShadingType,
  AlignmentType, LevelFormat, BorderStyle, convertInchesToTwip
} = require('docx');
const fs = require('fs');

const TWIP = (inch) => Math.round(inch * 1440);

function h1(text) {
  return new Paragraph({ text, heading: HeadingLevel.HEADING_1 });
}
function h2(text) {
  return new Paragraph({ text, heading: HeadingLevel.HEADING_2 });
}
function p(...runs) {
  if (typeof runs[0] === 'string' && runs.length === 1) {
    return new Paragraph({ text: runs[0] });
  }
  return new Paragraph({ children: runs.map(r => typeof r === 'string' ? new TextRun(r) : r) });
}
function bold(text) { return new TextRun({ text, bold: true }); }
function code(text) { return new TextRun({ text, font: 'Consolas', size: 18 }); }
function bullet(text) {
  return new Paragraph({ text, bullet: { level: 0 } });
}
function step(num, text) {
  return new Paragraph({
    children: [
      new TextRun({ text: `${num}  `, bold: true, size: 24, color: '2F5496' }),
      new TextRun({ text, size: 22 })
    ],
    spacing: { before: 120, after: 60 }
  });
}
function tip(text) {
  return new Paragraph({
    children: [
      new TextRun({ text: '💡 ', size: 20 }),
      new TextRun({ text, size: 20, color: '595959' })
    ],
    indent: { left: TWIP(0.3) },
    spacing: { before: 60, after: 60 }
  });
}
function warn(text) {
  return new Paragraph({
    children: [
      new TextRun({ text: '⚠ ', size: 20, bold: true }),
      new TextRun({ text, size: 20, color: '7B2C2C' })
    ],
    indent: { left: TWIP(0.3) },
    spacing: { before: 60, after: 60 }
  });
}
function blank() { return new Paragraph({ text: '', spacing: { before: 60, after: 60 } }); }

function makeTable(headers, rows) {
  const colWidths = [3000, 6600];
  return new Table({
    width: { size: 9600, type: WidthType.DXA },
    columnWidths: colWidths,
    rows: [
      new TableRow({
        children: headers.map((h, i) => new TableCell({
          width: { size: colWidths[i], type: WidthType.DXA },
          shading: { type: ShadingType.CLEAR, fill: '2F5496' },
          children: [new Paragraph({ children: [new TextRun({ text: h, bold: true, color: 'FFFFFF', size: 20 })] })]
        }))
      }),
      ...rows.map((row, ri) => new TableRow({
        children: row.map((cell, i) => new TableCell({
          width: { size: colWidths[i], type: WidthType.DXA },
          shading: { type: ShadingType.CLEAR, fill: ri % 2 === 0 ? 'F2F2F2' : 'FFFFFF' },
          children: [new Paragraph({ children: [new TextRun({ text: cell, size: 20 })] })]
        }))
      }))
    ]
  });
}

const doc = new Document({
  sections: [{
    properties: {
      page: {
        size: { width: 11906, height: 16838 },
        margin: { top: TWIP(1), right: TWIP(1), bottom: TWIP(1), left: TWIP(1.2) }
      }
    },
    children: [
      // 표지
      blank(),
      blank(),
      new Paragraph({
        children: [new TextRun({ text: 'LAN 설정 프로그램', bold: true, size: 52, color: '2F5496' })],
        alignment: AlignmentType.CENTER,
        spacing: { after: 200 }
      }),
      new Paragraph({
        children: [new TextRun({ text: '사용 설명서', size: 36, color: '595959' })],
        alignment: AlignmentType.CENTER,
        spacing: { after: 160 }
      }),
      new Paragraph({
        children: [new TextRun({ text: 'WOORINET WD-L700L 전용', size: 22, color: '888888' })],
        alignment: AlignmentType.CENTER,
        spacing: { after: 600 }
      }),
      blank(),
      blank(),

      // 시작 전 확인
      h1('시작 전 확인'),
      p('프로그램을 사용하기 전에 아래 두 가지를 확인하세요.'),
      blank(),
      new Paragraph({
        children: [bold('✔  USB 드라이버 설치'), new TextRun('  —  단말을 PC에 처음 연결한다면 드라이버 설치가 필요합니다.')],
        spacing: { before: 80, after: 80 }
      }),
      tip('장치 관리자(윈도우 키 + X → 장치 관리자)에서 "포트(COM & LPT)" 항목이 보이면 드라이버가 정상 설치된 것입니다.'),
      new Paragraph({
        children: [bold('✔  USB 케이블 연결'), new TextRun('  —  단말의 USB 포트와 PC를 케이블로 연결하세요.')],
        spacing: { before: 80, after: 80 }
      }),
      tip('케이블 연결 후 장치 관리자에서 COM 포트 번호(예: COM3)를 확인해 두면 편리합니다.'),
      blank(),

      // 프로그램 실행
      h1('프로그램 실행'),
      step('1', 'lanconf.exe 파일을 더블클릭합니다.'),
      warn('Windows 보안 경고 창이 뜨면 "추가 정보"를 클릭한 뒤 "실행"을 클릭하세요.'),
      blank(),

      // 단말 연결
      h1('단말 연결'),
      step('1', '화면 위쪽 드롭다운에서 COM 포트를 선택합니다.'),
      tip('포트가 보이지 않으면 "새로고침" 버튼을 클릭하세요.'),
      step('2', '"연결" 버튼을 클릭합니다.'),
      p('화면 아래 진행 상태 창에 연결 과정이 표시됩니다. 단말이 자동으로 재부팅되므로 약 30~60초 기다려 주세요.'),
      step('3', '오른쪽 위 상태 표시가 ● 연결됨(녹색)으로 바뀌면 연결 완료입니다.'),
      blank(),

      // 설정 읽기
      h1('현재 설정 확인'),
      step('1', '"현재 설정 읽기" 버튼을 클릭합니다.'),
      p('단말에 저장된 현재 네트워크 설정이 화면에 자동으로 채워집니다.'),
      blank(),

      // 설정 변경
      h1('설정 변경'),
      p('변경할 항목만 수정하고 "설정 쓰기" 버튼을 클릭하세요.'),
      blank(),
      makeTable(
        ['항목', '설명'],
        [
          ['게이트웨이 IP', '단말 내부 네트워크의 기본 게이트웨이 주소\n예) 192.168.1.1'],
          ['서브넷 마스크', '네트워크 범위를 나타내는 마스크\n예) 255.255.255.0'],
          ['DHCP 서버 활성화', '체크하면 단말이 연결된 기기에 IP를 자동으로 부여합니다.'],
          ['DHCP 시작 IP', 'IP 자동 부여 범위의 시작 주소\n예) 192.168.1.100'],
          ['DHCP 종료 IP', 'IP 자동 부여 범위의 끝 주소\n예) 192.168.1.200'],
        ]
      ),
      blank(),
      tip('DHCP를 끈 상태에서도 시작/종료 IP를 미리 입력해 두었다가 나중에 DHCP를 켤 수 있습니다.'),
      blank(),

      // 설정 저장 및 재부팅
      h1('설정 저장 및 적용'),
      step('1', '"설정 쓰기" 버튼을 클릭합니다.'),
      step('2', '쓰기가 완료되면 재부팅 여부를 묻는 창이 나타납니다.'),
      new Paragraph({
        children: [
          bold('  예  '), new TextRun('→  단말을 즉시 재부팅하여 설정을 적용합니다.'),
        ],
        spacing: { before: 60, after: 40 }
      }),
      new Paragraph({
        children: [
          bold('  아니오  '), new TextRun('→  재부팅 없이 연결 상태를 유지합니다. 설정은 다음 재부팅 때 적용됩니다.'),
        ],
        spacing: { before: 40, after: 60 }
      }),
      warn('설정을 실제로 적용하려면 반드시 재부팅이 필요합니다.'),
      blank(),

      // 종료
      h1('프로그램 종료'),
      p('화면 아래 "종료" 버튼 또는 창의 × 버튼을 클릭하세요.'),
      tip('단말이 연결된 상태에서 종료하면 자동으로 연결을 정리한 뒤 종료됩니다. 잠시 기다려 주세요.'),
      blank(),

      // 문제 해결
      h1('잘 안 될 때'),
      blank(),
      makeTable(
        ['증상', '해결 방법'],
        [
          ['포트 목록이 비어 있음', 'USB 케이블을 뽑았다가 다시 꽂은 후 "새로고침" 클릭'],
          ['연결이 60초 안에 안 됨', '선택한 COM 포트가 맞는지 확인 / 다른 프로그램 종료 후 재시도'],
          ['설정을 읽어오지 못함', '연결 후 단말이 완전히 켜질 때까지 잠시 기다렸다가 다시 시도'],
          ['프로그램이 실행되지 않음', '"추가 정보 → 실행" 클릭 / 백신 프로그램 예외 처리 후 재시도'],
        ]
      ),
      blank(),
    ]
  }]
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync('D:\\claude\\lanconf\\USER_MANUAL.docx', buf);
  console.log('Done: USER_MANUAL.docx');
});
