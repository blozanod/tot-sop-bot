// Build the SOP as a Word document.
//   node sop/build/build_docx.js [--validation sop/verification/results/summary.json]
// Then: soffice --headless --convert-to pdf --outdir sop sop/ToT-SOP.docx
//
// Inline markup used in every string below:
//   {o:Start Preshow}   a button chip, filled with the panel colour
//                       o orange · g green · bg bright green · bo bright orange
//                       w white · gr grey · dw light grey · rd red
//   **bold**
const fs = require('fs');
const path = require('path');
const d = require('docx');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Header, Footer,
  AlignmentType, WidthType, ShadingType, BorderStyle, PageNumber, HeadingLevel, LevelFormat,
  PageBreak, VerticalAlign, TabStopType,
} = d;

const ROOT = path.join(__dirname, '..');
const args = process.argv.slice(2);
const vIdx = args.indexOf('--validation');
const validation = vIdx >= 0 ? JSON.parse(fs.readFileSync(args[vIdx + 1], 'utf8')) : null;
const outIdx = args.indexOf('--out');
const OUT = outIdx >= 0 ? args[outIdx + 1] : path.join(ROOT, 'ToT-SOP.docx');

// ----------------------------------------------------------------- look
const FONT = 'Arial';
const NAVY = '1F4E79';
const W = 10080; // content width in DXA: Letter, 0.75" margins
// The team's legibility palette: five plain colours. Bright green / bright orange
// and the light grey of Attraction Closed are folded into green, orange and grey.
const CHIP = {
  o: ['FE9100', '111111'], g: ['10DE15', '111111'], bg: ['10DE15', '111111'], bo: ['FE9100', '111111'],
  w: ['FFFFFF', '111111'], gr: ['A6A6A6', '111111'], dw: ['A6A6A6', '111111'], rd: ['EE0000', 'FFFFFF'],
};
const HEAD = 'A5C9EB'; // table headers: light blue with black text

function runs(text, base = {}) {
  const out = [];
  for (const part of text.split(/(\{[a-z]+:[^}]+\}|\*\*[^*]+\*\*)/)) {
    if (!part) continue;
    let m;
    if ((m = part.match(/^\{([a-z]+):([^}]+)\}$/))) {
      const [fill, color] = CHIP[m[1]];
      out.push(new TextRun({
        ...base, text: ' ' + m[2] + ' ', bold: true, color,
        size: Math.max((base.size || 22) - 2, 16),
        shading: { type: ShadingType.CLEAR, fill, color: 'auto' },
        border: { style: BorderStyle.SINGLE, size: 4, color: '444444', space: 0 },
      }));
    } else if ((m = part.match(/^\*\*([^*]+)\*\*$/))) {
      out.push(new TextRun({ ...base, text: m[1], bold: true }));
    } else {
      out.push(new TextRun({ ...base, text: part }));
    }
  }
  return out;
}
const P = (text, opts = {}) => new Paragraph({ children: runs(text, opts.run || {}), spacing: { after: 100, line: 276 }, ...opts.para });
const H1 = (text, pageBreak = false) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: pageBreak, children: [new TextRun(text)] });
const H2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });
const bullet = (text) => new Paragraph({ numbering: { reference: 'dots', level: 0 }, children: runs(text), spacing: { after: 60, line: 276 } });
const box = (text) => new Paragraph({ children: [new TextRun({ text: '☐  ', size: 26 }), ...runs(text)], spacing: { after: 80 }, indent: { left: 360 } });

const thin = { style: BorderStyle.SINGLE, size: 4, color: 'A6A6A6' };
const borders = { top: thin, bottom: thin, left: thin, right: thin };
const margins = { top: 70, bottom: 70, left: 110, right: 110 };

function cell(content, width, o = {}) {
  const paras = (Array.isArray(content) ? content : [content]).map((c) =>
    c instanceof Paragraph ? c : new Paragraph({ children: runs(c, o.run || {}), spacing: { after: 40, line: 264 }, alignment: o.align, keepNext: !!o.keep }));
  return new TableCell({
    children: paras, width: { size: width, type: WidthType.DXA }, borders, margins,
    shading: o.fill ? { type: ShadingType.CLEAR, fill: o.fill, color: 'auto' } : undefined,
    verticalAlign: o.valign || VerticalAlign.TOP, columnSpan: o.span,
  });
}
function table(widths, header, rows, o = {}) {
  const trs = [];
  if (header) {
    trs.push(new TableRow({ tableHeader: true, cantSplit: true, children: header.map((h, i) =>
      cell(h, widths[i], { fill: o.headFill || HEAD, run: { bold: true, color: '000000', size: 20 } })) }));
  }
  for (const r of rows) {
    if (r.section) {
      trs.push(new TableRow({ cantSplit: true, children: [cell(r.section, W, { span: widths.length, fill: 'DCE6F1', run: { bold: true, color: NAVY, size: 20 } })] }));
      continue;
    }
    trs.push(new TableRow({ cantSplit: true, children: r.map((c, i) => {
      if (c && typeof c === 'object' && !(c instanceof Paragraph) && !Array.isArray(c)) return cell(c.text, widths[i], { ...c, run: { size: 20, ...(c.run || {}) } });
      return cell(c, widths[i], { run: { size: 20 } }); // arrays become one paragraph per item
    }) }));
  }
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: widths, rows: trs });
}
const gap = (pts = 6) => new Paragraph({ spacing: { after: pts * 20 }, children: [] });

function figure(file, widthPx, caption) {
  const buf = fs.readFileSync(path.join(ROOT, 'figures', file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 },
      children: [new ImageRun({ type: 'png', data: buf, transformation: { width: widthPx, height: Math.round(widthPx * h / w) },
        altText: { title: caption, description: caption, name: file } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 }, children: [new TextRun({ text: caption, italics: true, size: 18, color: '555555' })] }),
  ];
}

// ----------------------------------------------------------------- content
const body = [];

// Title block
body.push(new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: 'VENTURE ENGINEERING SYSTEMS LIMITED (VESL)  ·  STANDARD OPERATING PROCEDURE', size: 18, bold: true, color: '7F7F7F' })] }));
body.push(new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: 'The Twilight Zone Tower of Terror', size: 44, bold: true, color: NAVY })] }));
body.push(new Paragraph({ spacing: { after: 200 }, border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: NAVY, space: 6 } },
  children: [new TextRun({ text: 'RideControl panel operation for maximum guest throughput', size: 28, color: '404040' })] }));

body.push(table([2600, 7480], null, [
  [{ text: '**SOP number**', fill: 'F2F2F2' }, 'VESL-ToT-001'],
  [{ text: '**Revision**', fill: 'F2F2F2' }, '1.0 (first issue)'],
  [{ text: '**Effective date**', fill: 'F2F2F2' }, '4 December 2026'],
  [{ text: '**Applies to**', fill: 'F2F2F2' }, 'Tower of Terror simulator, RideControl panel: two TV rooms, three elevators, one shared track'],
  [{ text: '**Prepared by**', fill: 'F2F2F2' }, 'VESL consulting team: [team name; member names]'],
  [{ text: '**Prepared for**', fill: 'F2F2F2' }, 'Disney Experiences, attraction operations'],
  [{ text: '**Approved by**', fill: 'F2F2F2' }, '______________________________     Date: ____________'],
]));
body.push(gap(4));

body.push(H1('1. Purpose and scope'));
body.push(P('This procedure tells the RideControl operator **what to look at and which button to press** at every point of the operating day, so that the attraction carries as many guests as the panel allows. It covers start-up, normal operation, the end of the day and unusual situations. It assumes standard attraction training and no knowledge of the ride control system.'));
body.push(H2('1.1 The procedure in brief'));
body.push(P('Open the attraction with **one TV room and one elevator**, then bring the other three units into service one at a time as the day builds (steps S1–S4). From then on, repeat **one scan of the panel** (steps L0–L6): keep every unit that should be in service switched on, send any elevator that is ready, start any preshow that is ready, unload any TV room that is ready, and load guests into elevators and TV rooms **only when a full load of 21 is waiting** (opening an elevator\'s doors does not load anyone). The flowchart in Section 4 is the whole procedure on one page.'));
body.push(H2('1.2 Three rules that apply at all times'));
body.push(table([500, 9580], null, [
  [{ text: '**1**', align: AlignmentType.CENTER, fill: 'DCE6F1' }, '**Press once, then watch.** A button changes within a moment of being pressed. If it does not, see U1. Attraction, Automatic Doors, the Enabled/Disabled switches and Doors are switches: **a second press undoes the first.**'],
  [{ text: '**2**', align: AlignmentType.CENTER, fill: 'DCE6F1' }, '**Watch for 0 and 21.** Every counter check in this procedure is one of three: **reads 21**, **reads 0**, or **below 21**. No other number calls for a press.'],
  [{ text: '**3**', align: AlignmentType.CENTER, fill: 'DCE6F1' }, '**Orange means act, except on a door.** On an action button, {o:orange} means "ready: press me". On Doors, Entrance and Exit it means "moving: wait".'],
]));
body.push(gap(4));
body.push(H2('1.3 Terms'));
body.push(P('**Unit**: one TV room or one elevator (five in all). **In service**: the unit\'s Enabled/Disabled switch is green. **Cue**: the button colour, plus a counter reading where stated, that tells you to press.'));

// 2. Panel
body.push(H1('2. Reading the panel', true));
body.push(...figure('panel_overview.png', 560, 'Figure 1. The RideControl panel at the start of the day, before step S1: Attraction Closed, and every TV room and elevator Disabled.'));
body.push(H2('2.1 What the colours mean'));
body.push(table([1500, 3880, 2100, 2600], ['Colour', 'On an action button', 'On Doors, Entrance, Exit', 'On a switch (Enabled/Disabled, Automatic Doors)'], [
  [{ text: 'Grey', fill: '999999', run: { bold: true } }, 'Not available. Do not press.', 'Not available.', 'Off. Switch on only at S2, S3 or L0.'],
  [{ text: 'White', fill: 'FFFFFF', run: { bold: true } }, 'Available, idle.', 'Closed.', '—'],
  [{ text: 'Orange', fill: 'FF9933', run: { bold: true } }, '**Ready: your cue to press.**', '**Moving: wait.** Not a cue.', '—'],
  [{ text: 'Green', fill: '66CC33', run: { bold: true } }, 'In progress: busy. Wait for a cue.', 'Open.', 'On. Leave it on.'],
  [{ text: 'Bright green', fill: '00FF00', run: { bold: true } }, 'Dispatch Elevator only: **ready to dispatch.**', '—', '—'],
  [{ text: 'Bright orange', fill: 'FF9900', run: { bold: true } }, 'Dispatch Elevator only: **on its ride**. Wait.', '—', '—'],
  [{ text: 'Red', fill: 'FF0000', run: { bold: true, color: 'FFFFFF' } }, 'Track only: **Track Locked**. No dispatch.', '—', '—'],
  [{ text: 'Light grey', fill: 'CCCCCC', run: { bold: true } }, 'Attraction only: **Attraction Closed**. Read the words; the shade is close to white.', '—', '—'],
]));
body.push(gap(4));
body.push(H2('2.2 The counters'));
body.push(P('Each TV room and each elevator has two counters. **Waiting** is the number of guests queued for that unit. **Loaded** is the number inside it. A full load is **21** in a TV room and in an elevator. The procedure only asks whether a counter **reads 21**, **reads 0**, or is **below 21**. Front Waiting, Back Waiting and Visitor Counter are information only.'));

// 3. Buttons
body.push(H1('3. Buttons and what they do', true));
body.push(P('Each button is shown with its words and the colour it has **when it is your cue**.'));
const BW = [2350, 3330, 3480, 920];
body.push(table(BW, ['Button', 'What it does', 'Press it when', 'Step'], [
  { section: 'TV ROOM: one set each in TV Room 1 and TV Room 2' },
  ['{gr:TVR1 Disabled}', 'Puts the room in service (green when on).', 'TV Room 1: start-up. TV Room 2: right after TV Room 1\'s first load. **Never when green.**', 'S3, L0'],
  ['{w:Load TV Room}', 'Lets the waiting guests in. Green while they enter.', 'White, Waiting reads **21** and Loaded reads **0**.', 'L6'],
  ['{o:Start Preshow}', 'Starts the preshow: {g:Preshow Active}.', 'Orange.', 'L2'],
  ['{o:Unload TV Room}', 'Sends the guests out towards the elevators: {g:Unload Active}.', 'Orange, and the other room does **not** read Unload Active.', 'L3'],
  [['{w:Entrance Closed}', '{w:Exit Closed}'], 'Worked by Automatic Doors (Closed / Moving / Open).', '**Never.**', '—'],
  { section: 'ELEVATOR: one set each in Elevators 1, 2 and 3' },
  ['{gr:Elevator 1 Disabled}', 'Puts the elevator in service (green when on).', 'Elevator 1: start-up. Elevator 2 / 3: right after Elevator 1 / 2\'s first load. **Never when green.**', 'S3, L0'],
  ['{w:Doors Closed}', 'Opens the doors ({o:Doors Moving}, then {g:Doors Open}); boards nobody. They close by themselves when full.', 'White, and Loaded is **below 21**.', 'L5'],
  ['{o:Load Elevator}', 'Lets the waiting guests in: {g:Loading Active} until full.', 'Orange, and Waiting reads **21**.', 'L4'],
  ['{bg:Dispatch Elevator}', 'Sends the elevator on its ride. Turns {bo:bright orange} and locks the track until it is back.', 'Bright green, and Track reads Track Ready. **One elevator per Track Ready.**', 'L1'],
  { section: 'RIDECONTROL' },
  ['{dw:Attraction Closed}', 'Opens the attraction: {w:Attraction Active}. A second press closes it.', 'At start-up; again only if it reads Attraction Closed.', 'S1, U2'],
  ['{g:Automatic Doors}', 'Works the TV-room doors. **Must stay green.**', 'Only if it is grey while the attraction is Active.', 'S2, U4'],
  [['{g:Track Ready}  {rd:Track Locked}', 'Daytime, Show Fullscreen, Ride SFX, TV Room Sound, BGM'], ['Track: an indicator, read at L1.', 'The five toggles: not used.'], '**Never**, except to undo your own mistaken press (U12). Leave the toggles as found, whatever they read.', '—'],
]));

// 4. Flowchart
body.push(H1('4. Operating flowchart', true));
body.push(...figure('flowchart.png', 560, 'Figure 2. The whole procedure on one page. Keep it beside the panel.'));

// 5. Procedure
body.push(H1('5. Step-by-step procedure', true));
body.push(H2('5.1 Before you start'));
body.push(bullet('The simulator is loaded and the **whole** RideControl panel is on screen.'));
body.push(bullet('Attraction reads {dw:Attraction Closed} and the TV room and elevator buttons are grey. This is normal at the start of the day.'));
body.push(bullet('Have the start-up checklist in 5.2 to hand, to tick during the day.'));
body.push(H2('5.2 Start-up (once, at the start of the day)'));
body.push(table([700, 2300, 4380, 2700], ['Step', 'Look at', 'Do', 'You should then see'], [
  ['**S1**', 'Attraction.', 'Press {dw:Attraction Closed} once. Press nothing else until it reads Attraction Active.', 'It reads {w:Attraction Active}. The buttons come out of grey.'],
  ['**S2**', 'The six toggles at the top of RideControl.', '{g:Automatic Doors} must be green. If it is grey **now that the attraction is Active**, press it once. Do **not** touch Daytime, Show Fullscreen, Ride SFX, TV Room Sound or BGM.', 'Automatic Doors green.'],
  ['**S3**', 'TV Room 1 and Elevator 1 switches.', 'Press {gr:TVR1 Disabled} once and {gr:Elevator 1 Disabled} once.', 'Both read Enabled (green). TV Room 1\'s Waiting starts to fill.'],
  ['**S4**', 'The checklist below.', 'Leave TV Room 2, Elevator 2 and Elevator 3 **off** for now. Each one is switched on at the moment the checklist gives. Go to the operating loop, 5.3.', 'The units come into service one at a time.'],
]));
body.push(gap(3));
body.push(P('**Start-up checklist.** Tick a box the moment its load happens, then make its press straight away:', { para: { spacing: { after: 60 } } }));
body.push(box('**TV Room 1 loaded** for the first time (L6). Straight away: press {gr:TVR2 Disabled}.'));
body.push(box('**Elevator 1 loaded** for the first time (L4). Straight away: press {gr:Elevator 2 Disabled}.'));
body.push(box('**Elevator 2 loaded** for the first time (L4). Straight away: press {gr:Elevator 3 Disabled}.'));
body.push(P('Once a box is ticked, the unit it names after "press" should be in service for the rest of the day. If it reads Disabled at any later scan, step L0 switches it on. This staged start is how the reference configuration was run (Appendix A).', { run: { size: 20, italics: true } }));

body.push(H2('5.3 Operating loop (repeat for the rest of the day)'));
body.push(P('Scan the panel in the order L0 to L6. At each step, check **every unit** the step names. If the cue is there, press the button **once**, then go on to the next step. After L6, go back to L0. If nothing is ready, keep watching the panel.'));
body.push(bullet('**Order.** Make **every** press that is due in one scan, in step order L0 to L6. Within a step, take the units in number order. Dispatch (L1) sits near the top because all three elevators share one track.'));
body.push(bullet('**Busy units.** A unit showing green (Loading Active, Preshow Active, Unload Active) is busy. Leave it until it shows a cue.'));
body.push(bullet('**New cues.** If a press creates a new cue, for example a unit you have just switched on, you will meet it at its step or on the next scan. A checklist press is the exception: make it **straight after** the first load it follows.'));

const SW = [1700, 8380];
// a single-cell header row needs a span: patch it in table() via object span
function stepTable(id, title, rows) {
  const trs = [new TableRow({ cantSplit: true, children: [cell(`**${id}   ${title}**`, W, { span: 2, fill: HEAD, run: { color: '000000', bold: true, size: 22 }, keep: true })] })];
  rows.forEach(([k, v], i) => {
    const keep = i < rows.length - 1;
    trs.push(new TableRow({ cantSplit: true, children: [cell(`**${k}**`, SW[0], { fill: 'F2F2F2', run: { size: 20 }, keep }), cell(v, SW[1], { run: { size: 20 }, keep })] }));
  });
  return [new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: SW, rows: trs }), gap(4)];
}
body.push(...stepTable('L0', 'Keep the right units in service', [
  ['Look at', 'The Enabled/Disabled switch of each TV room and elevator, and Automatic Doors.'],
  ['Cue', 'A unit that should be in service reads {gr:Disabled} (grey). **TV Room 1 and Elevator 1: always, all day, not only at start-up.** TV Room 2 / Elevator 2 / Elevator 3: once TV Room 1 / Elevator 1 / Elevator 2 has had its first load, i.e. its checklist box is ticked. Also: {gr:Automatic Doors} reads grey.'],
  ['Press', 'Its {gr:Disabled} switch, once. Automatic Doors: press it once.'],
  ['You then see', 'It turns green.'],
  ['Never', 'Press a switch that reads Enabled (green): that takes the unit out of service.'],
]));
body.push(...stepTable('L1', 'Dispatch an elevator', [
  ['Look at', 'Dispatch Elevator on each elevator, and Track.'],
  ['Cue', 'Dispatch Elevator is {bg:bright green} **and** Track reads {g:Track Ready}. This holds even while that elevator\'s doors still read Doors Moving.'],
  ['Press', '{bg:Dispatch Elevator}, on **one elevator only**. If more than one is bright green, choose the **lowest-numbered**.'],
  ['You then see', 'It turns {bo:bright orange} and Track reads {rd:Track Locked} until the elevator is back. Dispatch the next elevator only when Track reads Track Ready again.'],
  ['Never', 'Press Dispatch Elevator while Track reads Track Locked.'],
]));
body.push(...stepTable('L2', 'Start a preshow', [
  ['Look at', 'Start Preshow on each TV room.'],
  ['Cue', 'Start Preshow is {o:orange}. The room is full.'],
  ['Press', '{o:Start Preshow}.'],
  ['You then see', 'It reads {g:Preshow Active}. When the preshow is over, that room\'s Unload TV Room turns orange (L3).'],
]));
body.push(...stepTable('L3', 'Unload a TV room', [
  ['Look at', 'Unload TV Room on **both** TV rooms.'],
  ['Cue', 'Unload TV Room is {o:orange} **and** the other TV room does **not** read {g:Unload Active}.'],
  ['Press', '{o:Unload TV Room}. If both rooms are orange, **TV Room 1 first**. Unload TV Room 2 once TV Room 1 no longer reads Unload Active.'],
  ['You then see', 'It reads {g:Unload Active}, the Exit opens, and Loaded counts down to 0. The guests move on to the elevator queues.'],
  ['Never', 'Unload both rooms at the same time. The attraction cannot do it.'],
]));
body.push(...stepTable('L4', 'Load an elevator', [
  ['Look at', 'Load Elevator and the Waiting counter of each elevator.'],
  ['Cue', 'Load Elevator is {o:orange} **and** that elevator\'s Waiting reads **21**.'],
  ['Press', '{o:Load Elevator}.'],
  ['You then see', 'It reads {g:Loading Active} and Loaded counts up to 21. The doors close by themselves and Dispatch Elevator turns bright green (L1).'],
  ['Checklist', 'First press on **Elevator 1**: straight away, switch on Elevator 2 and tick its box. First press on **Elevator 2**: the same for Elevator 3.'],
  ['Never', 'Load with fewer than 21 waiting.'],
]));
body.push(...stepTable('L5', 'Open an elevator\'s doors', [
  ['Look at', 'Doors and the Loaded counter of each elevator.'],
  ['Cue', 'Doors reads {w:Doors Closed} (white) **and** that elevator\'s Loaded is **below 21**.'],
  ['Press', '{w:Doors Closed}.'],
  ['You then see', '{o:Doors Moving}, then {g:Doors Open}. Load Elevator turns orange (L4).'],
  ['Note', 'Opening the doors boards nobody. Guests board only at L4, when Waiting reads 21, so open the doors **whatever the Waiting count**.'],
  ['Never', 'Press Doors when Loaded reads 21: the elevator is full or on its ride. Never press it while it reads Doors Moving or Doors Open.'],
]));
body.push(...stepTable('L6', 'Load a TV room', [
  ['Look at', 'Load TV Room, Waiting and Loaded of each TV room.'],
  ['Cue', 'Load TV Room is {w:white} **and** Waiting reads **21** **and** Loaded reads **0**.'],
  ['Press', '{w:Load TV Room}.'],
  ['You then see', 'It turns green, the Entrance opens, and Loaded counts up to 21. Then Start Preshow turns orange (L2).'],
  ['Checklist', 'First press on **TV Room 1**: straight away, switch on TV Room 2 and tick its box.'],
  ['Never', 'Press it while Loaded is above 0. Load TV Room stays white while the room is busy, so **Loaded = 0 is the only sign that the room is empty.**'],
]));
body.push(H2('5.4 End of the operating day'));
body.push(P('Keep running the operating loop until the simulator ends the day. Do not close the attraction or switch units off early. Do not start part-loads at any time, including at the end of the day (U9).'));

// 6. Unusual situations
body.push(H1('6. Unusual situations', true));
body.push(P('**Basis** says how each response is known. **Observed**: seen in the simulator. **Confirmed**: confirmed by the engineering team from simulator testing. **Untested**: engineering judgement that has not been tried in the simulator; report the outcome so the procedure can be updated.'));
body.push(table([720, 2300, 5640, 1420], ['#', 'Situation', 'What to do', 'Basis'], [
  ['**U1**', 'A button has not changed a couple of seconds after you pressed it.', 'Wait about two seconds. On your next scan, if the cue is still there, press **once** more. Never press repeatedly: Attraction, the Enabled switches and Doors undo themselves on a second press.', 'Untested'],
  ['**U2**', 'Attraction reads {dw:Attraction Closed} during the day. The TV room and elevator buttons are grey.', 'Press Attraction once and wait for {w:Attraction Active}. Press nothing else until it does. Then carry on from S2: check Automatic Doors, and L0 switches the units back on.', 'Untested'],
  ['**U3**', 'A unit\'s switch reads Disabled (grey), but it should be in service.', 'Step L0: press its {gr:Disabled} switch once.', 'Untested'],
  ['**U4**', '{gr:Automatic Doors} is grey while the attraction reads Active.', 'Press it once (step L0); it turns green. The procedure relies on it to open and close the TV-room doors.', 'Untested'],
  ['**U5**', 'More than one Dispatch Elevator is bright green.', 'Dispatch the lowest-numbered elevator. Dispatch the next when Track reads Track Ready again.', 'Observed: dispatch locks the track'],
  ['**U6**', 'Both Unload TV Room buttons are orange.', 'Unload TV Room 1. Unload TV Room 2 when TV Room 1 no longer reads Unload Active.', 'Confirmed'],
  ['**U7**', 'You pressed Load TV Room and nothing happened.', 'The room is not empty yet. Wait for its Loaded to read 0, then press again.', 'Confirmed'],
  ['**U8**', 'Track reads {rd:Track Locked}.', 'Normal while an elevator is on its ride: its Dispatch Elevator is bright orange. Never dispatch. If Track stays red and **no** Dispatch Elevator is bright orange, inform your supervisor.', 'Untested'],
  ['**U9**', 'A Waiting counter stays below 21 for a long time, e.g. a quiet period or near closing.', 'Keep waiting. This procedure loads only full units of 21. Do not improvise part-loads.', 'Untested'],
  ['**U10**', 'A button shows a colour or words that this SOP does not describe.', 'Do not press anything on that unit. Keep operating the others. Note the time and what you saw, and report it.', '—'],
  ['**U11**', 'The simulator freezes or shows an error screen.', 'Inform your supervisor. Reload the simulator and restart from S1.', 'Untested'],
  ['**U12**', 'You pressed the wrong button.', 'Attraction: see U2. An Enabled switch: L0 switches it back on. Automatic Doors: see U4. Daytime, Show Fullscreen, Ride SFX, TV Room Sound or BGM: press it once more to put it back. Doors: nothing to do; L5 opens them again when needed.', 'Untested'],
]));

// Appendix A
body.push(gap(6));
body.push(H1('Appendix A. Basis of this procedure'));
body.push(P('The steps reproduce the operating strategy of VESL\'s automated reference controller, which scored **7,822 points** in the simulator. That controller reads the panel about 25 times a second and repeats a press until the simulator accepts it. A person cannot work that way. Where the controller relied on repetition, this procedure states the one moment to press instead:'));
body.push(table([700, 4300, 5080], ['', 'Reference controller', 'This procedure, and why'], [
  ['**D1**', 'Presses Load TV Room whenever Waiting reads 21, including during the preshow and while unloading.', 'Press only when Loaded also reads 0. The simulator ignores the press while the room is busy (confirmed by the engineering team).'],
  ['**D2**', 'TV Room 2 waits for TV Room 1 to finish unloading; TV Room 1 does not wait for TV Room 2.', 'Neither room unloads while the other reads Unload Active; TV Room 1 first. Both rooms cannot unload at once (confirmed).'],
  ['**D3**', 'Can press two Dispatch buttons in the same instant.', 'One elevator per Track Ready, lowest number first. The track locks after the first dispatch.'],
  ['**D4**', 'Presses Attraction and the Enabled switches together at start-up.', 'Attraction first; everything else once it reads Active. Until then the TV room and elevator buttons are grey and cannot be used.'],
  ['**D5**', 'Never touches Automatic Doors; depends on it being on.', 'Checked at start-up (S2); restored if it is ever off (U4).'],
  ['**D6**', 'Elevator 2 opens its doors on a slightly different reading from Elevators 1 and 3.', 'One door rule for all three elevators: Doors Closed and Loaded below 21.'],
]));
body.push(gap(4));
body.push(P('The step logic is also kept as code beside the controller. It was checked against the controller on 36 test situations: 12 real panel screenshots and 24 described panels. Every difference between the two is one of D1–D6 above.'));

if (validation) {
  body.push(H1('Appendix B. Independent-reader test'));
  for (const line of validation.paragraphs) body.push(P(line));
  if (validation.table) body.push(table(validation.table.widths, validation.table.header, validation.table.rows));
}

body.push(H1(validation ? 'Appendix C. Revision history' : 'Appendix B. Revision history'));
body.push(table([1300, 2000, 6780], ['Revision', 'Date', 'Change'], [
  ['1.0', '4 December 2026', 'First issue.'],
]));

// ----------------------------------------------------------------- document
const doc = new Document({
  creator: 'VESL', title: 'SOP VESL-ToT-001 — Tower of Terror RideControl Operation',
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: NAVY }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: '262626' }, paragraph: { spacing: { before: 180, after: 80 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: 'dots', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1080, bottom: 1080, left: 1080, right: 1080, header: 500, footer: 500 } } },
    headers: { default: new Header({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: W }],
      children: [new TextRun({ text: 'Tower of Terror — RideControl Operation', size: 16, color: '7F7F7F' }),
        new TextRun({ text: '\tSOP VESL-ToT-001  ·  Rev 1.0', size: 16, color: '7F7F7F' })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: W }],
      children: [new TextRun({ text: 'Uncontrolled when printed', size: 16, color: '7F7F7F' }),
        new TextRun({ children: ['\tPage ', PageNumber.CURRENT, ' of ', PageNumber.TOTAL_PAGES], size: 16, color: '7F7F7F' })] })] }) },
    children: body,
  }],
});

Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(OUT, buf); console.log('wrote', OUT, buf.length, 'bytes'); });
