// The catalog is also used from Node. Bind the browser controls only at startup.
let english = false;
export const isEnglish = () => english;
export const t = (zh, en) => english ? en : zh;
export const countOf = (n, noun, plural = noun + 's') => n + ' ' + (n === 1 ? noun : plural);

export function bindLanguage(refresh) {
  const root = document.documentElement;
  const button = document.getElementById('lang');
  const embedded = window.parent !== window && typeof window.silvervilleLabel === 'function';
  // Only opt-in captions belong to the board. Keep icons, controls and embedded assets intact.
  const labels = [];
  for (const node of document.querySelectorAll('[data-en]')) {
    const text = [...node.childNodes].find(child => child.nodeType === 3 && child.data.trim());
    const zh = text.data;
    labels.push(() => { text.data = t(zh, node.dataset.en); });
  }
  for (const attr of ['title', 'aria-label', 'placeholder']) {
    for (const node of document.querySelectorAll('[data-en-' + attr + ']')) {
      const zh = node.getAttribute(attr), en = node.getAttribute('data-en-' + attr);
      labels.push(() => node.setAttribute(attr, t(zh, en)));
    }
  }
  function apply(en, initial = false) {
    if (!initial && english === en) return;
    english = en;
    root.lang = t('zh-CN', 'en');
    for (const update of labels) update();
    button.setAttribute('aria-pressed', String(english));
    if (!initial) {
      refresh();
      document.dispatchEvent(new Event('silverville:language'));
    }
  }
  // The city viewer sets the iframe's root language when its settings change.
  const hostedEnglish = () => embedded && window.parent.document.documentElement.lang === 'en';
  apply(/^#en(?:-tour)?$/i.test(location.hash) || hostedEnglish(), true);
  if (embedded) {
    new MutationObserver(() => apply(root.lang === 'en')).observe(root, {
      attributes:true, attributeFilter:['lang']
    });
  }
  button.addEventListener('click', () => {
    const next = !english;
    if (embedded && hostedEnglish() !== next) {
      window.parent.document.querySelector('#languages button[value="' + (next ? 'en' : 'zh') + '"]')?.click();
    }
    apply(next);
  });
}

const sections = {
  住宅:'Housing', 公共服务:'Public services', 商业与产业:'Business and industry',
  能源与电网:'Energy and power grid', 交通:'Transport', 绿地与河流:'Parks and water',
  交通线路:'Transport routes'
};
export const englishSection = section => sections[section] || section;

const categories = {
  D:'Detached houses', B1:'Shops and malls', B2:'Office buildings', B3:'Industrial area',
  E1:'Wind turbines', E2:'Solar arrays', E3:'Nuclear microreactor', E4:'Gas power plant',
  T1:'Silver Creek Station', field:'Sports fields', trail:'Riverside paths', reserve:'Future development',
  eco:'Bank protection', P8:'Island pavilion'
};
export const englishCategory = c => categories[c.key] || c.en;
export const categoryName = c => t(c.cn, englishCategory(c));

const names = {
  公寓:'Apartment building', 临河公寓:'Waterfront apartments', 独栋:'Detached house', 联排:'Townhome',
  社区商场:'Shopping center', 办公楼:'Office building', 工业区:'Industrial area', 酒店:'Hotel',
  风电:'Wind turbine', 西南光伏:'Southwest solar array', 东南光伏:'Southeast solar array',
  微型核电:'Nuclear microreactor', 天然气:'Gas power plant', 银溪站:'Silver Creek Station',
  岛上凉亭:'Island pavilion', 西北发展预留地:'Northwest reserve', 西岸绿带:'West greenway', 东岸绿带:'East greenway',
  西岸步道:'West bank path', 东岸步道:'East bank path', 社区步行接驳:'Neighborhood paths',
  '北桥 · 站前线':'North Bridge', '南桥 · 校园线':'South Bridge', 上岛步行桥:'Island footbridges',
  东西城铁:'East–west railway', 站前干线:'Station route', 斜街线:'Diagonal route', 校园线:'Campus route',
  配电干线:'Distribution lines', 块石护脚:'Rock revetment'
};
export const englishPart = b => b.members ? 'Townhome strip · ' + countOf(b.units, 'home')
  : names[b.cn] || b.en;
export const partName = b => b.key === 'A' ? t('临河公寓', 'Waterfront apartments') : t(b.cn, englishPart(b));

const hints = {
  A:'All six waterfront buildings have clear sightlines to the creek in the model. Views from individual apartments are unverified. A02, A03, A05 and A06 have direct paths to the river walks. A01 is near the station and A04 near the high school. Each building has 50 apartments. Mark floors every 3 mm.',
  D:'Each house measures 6 × 7.5 × 7.5 mm. Stack white board to a thickness of 7.5 mm. Cut strips 7.5 mm wide, then cut a house every 6 mm.',
  R:'The townhomes cluster near the creek on both banks. Cut each row (L01–L24) as one strip. Start at the dot on the plan and mark a dividing line every 4.5 mm.',
  S:'The elementary and middle schools (S1 and S2) share the west campus. The high school (S3) is on the east bank. Each campus has a sports field. S3 also shows rooftop solar panels.',
  C3:'Make the jail separately from the courthouse. Place it at C3 and add a sign.',
  C4:'The hospital sits on the north–south street on the east bank. Add a red cross to the roof.',
  C1:'City hall stands beside the civic plaza on the east bank, facing the main street across the creek.',
  C2:'The courthouse sits between city hall and the jail on the east bank.',
  B2:'Phase 1 has nine office buildings. B2 marks the office park west of Silver Creek Station. The eight O buildings sit along the outer edges of town, leaving more space near the river for homes and public paths.',
  B1:'Use one large block for the shopping center and smaller blocks for shops along the streets.',
  H:'Two hotels serve the station and the main street in Phase 1.',
  B3:'The factories sit beside the railway in the northeast, away from schools. W1 is a proposed water quality checkpoint downstream of the industrial area.',
  farm:'F1 and F2 lie upstream in the northwest and northeast. Areas include working space and cannot predict crop yields. The plots are printed on the map. No cutting is needed. Check farm runoff when assessing drinking water.',
  E1:'Three turbines stand about 104.2 mm apart in an east–west line in the southwest. Wind blows from the south. Two solar arrays sit just north of the turbines.',
  E2:'Two arrays in the southwest and three in the southeast cover 375 cm² on the model, or 5.4 hectares. Raise the north edge of the dark blue grid paper to form a gentle slope.',
  E3:'E3 is a classroom proposal on the southeast bank, downstream. The outline marks the plot only. Safety and public water supply still need review. We propose joint water testing with our neighbor at W2 on the southern boundary.',
  E4:'The gas power plant sits north of the railway next to substation G1.',
  G1:'The substation connects all four power sources to both banks. Turn on Grid to see the lines and connection points.',
  T1:'Align the station with the east–west tracks. The bus stop is separate from the station building. Turn on Bus to see where U1 and U2 meet beyond the west approach to North Bridge.',
  park:'Island Park is a public, pedestrian-only space of about 9,620 m². Two wooden footbridges link the banks via winding paths and shaded benches. The waterfront stays open to everyone.',
  field:'Place one sports field beside each campus. Keep the field markings and walking entrances clear.',
  river:'Silver Creek flows south. W0 points upstream beyond the map for a water supply study. W1 is downstream of industry. W2 is a proposed joint water check at the southern boundary. Cover blue-green paper with thin PET and raise both banks and the island with 1 mm card.',
  bridge:'T2 and T5 have 4 lanes per deck, 2 each way. Through traffic and buses take the upper decks via four identical straight ramps. Lower decks end at T-junctions with the river roads. T3W and T3E are for walkers only. T6 carries trains.',
  trail:'Both riverside paths are 3.2 mm wide, with grassy slopes by the water. The island loop is 2.45 mm wide. Cross the street and take the footbridge onto the island.',
  bus:'U1 takes the upper deck of North Bridge T2. U3 takes the upper deck of South Bridge T5. Both use straight ramps to reach the outer streets. U2 follows the west bank diagonal to Silver Creek Station. Check stops and frequency in Capacity.',
  rail:'One rail line crosses the creek and serves Silver Creek Station. Five purple lines mark noise barriers beside homes. Keep the lines or fold 3 mm paper screens with the tabs facing the homes.',
  grid:'Dashed orange lines link the power sources, substation and users. Check supply and demand separately in Capacity.',
  reserve:'This 80 × 81 mm plot in the northwest represents about 0.93 hectares. It opens as a public lawn in Phase 1. Future use depends on demand for jobs, school places and housing.',
  eco:'RP1–6 protect sections of both banks. RP7 and RP8 protect the tips of the island. BK1 and BK2 are rest areas. Rain gardens RG1 and RG2 collect clean runoff near the sports fields. The bank design still needs hydrological testing.',
  P8:'Glue the pavilion to the eastern half of the island, clear of the seam and the loop path.'
};
export const categoryHint = c => t(c.hint, hints[c.key] || englishCategory(c));

export function methodOf(b) {
  if (!english) return b.method || '';
  if (b.key === 'D' || b.key === 'R') {
    const length = b.members ? b.w : b.units * 4.5;
    const cut = b.key === 'D' ? 'Cut a house every 6 mm.'
      : 'Cut the row to ' + length + ' mm and mark each home at 4.5 mm intervals.';
    return 'Glue 5 mm and 2.5 mm white boards together and cut strips 7.5 mm wide. ' + cut;
  }
  if (b.key === 'E1') return 'Use white card. Set the hub 30.8 mm above the base, glue down the folded tabs and face the blades south.';
  if (b.key === 'E2') return 'Cut out the dark blue array. Prop the north edge up with 1.5 mm card and glue the south edge flat.';
  const layers = b.method?.match(/\d+(?:\.\d+)? mm × \d+/g);
  const finish = {A:' Mark floors every 3 mm.', C4:' Add a cross to the roof.', P8:' Draw stripes on the roof.'};
  return (layers ? 'Stack layers to match the footprint (' + layers.join(' + ') + ').' : '') + (finish[b.key] || '');
}
