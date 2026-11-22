/**
 * 全店 464 条商品分类与车型治理引擎（只读内存治理，不改根 CSV 原文件）
 *
 * 严格执行《进度汇报/20261111_类目归类规则_待确认.md》与《20261113_车型与类目真动手记录.md》五条铁律：
 * - 规则 1：按「先分整机与配件，再看装在车的哪个部位、起什么作用」归类，绝不按标题里的修饰词（Wheeled / Plastic Body / Sealed / Handler）归类
 * - 规则 2：一件货只归一个主部位分类（整机设备 / 轮系 / 电气与电池 / 车身 / 手柄）
 * - 规则 3：标题里的品牌词、车型词、材质词（Stainless Steel / Sealed / PU Tires）不误导主分类
 * - 规则 4：正式单列「电气与电池 (Electrical and Batteries)」大类，收拢原先散落在车身、密封件包、轮系、操纵开关、整机里的电池、充电机、电机、控制器、接触器、电磁制动器与车灯
 * - 规则 5：合并同义子类（「承载轮」与「承重轮」统一归为「承重轮与工业脚轮」），清零 9 件「未分类」商品
 */

export const GOVERNED_CATEGORIES = [
  {
    key: '车身',
    titleCn: '车身及车架配件',
    titleEn: 'Body and Frame Parts',
    descCn: '转向节、转向轮毂、横拉杆/连杆、主销/定位销轴、重型货叉与属具、驱动护罩、制动毂与刹车蹄片',
    descEn: 'Steering knuckles, hubs, tie rods, king pins, forklift forks, clamps, guards & brake hubs/shoes',
    sampleImage: 'https://sc04.alicdn.com/kf/H403170b86f2a4350a639b73622dbc976T.png',
  },
  {
    key: '轮系',
    titleCn: '车轮与脚轮',
    titleEn: 'Wheels and Castors',
    descCn: '聚氨酯(PU)承重轮、驱动轮、工业万向脚轮、实心/充气胎、门架/关节轴承、不锈钢输送滚筒与牛眼轮',
    descEn: 'PU load wheels, drive wheels, industrial castors, tires, mast/joint bearings & conveyor rollers',
    sampleImage: 'https://sc04.alicdn.com/kf/H44342ebff18b436391e4297260691d5di.png',
  },
  {
    key: '手柄',
    titleCn: '手柄与操纵件',
    titleEn: 'Handles and Controls',
    descCn: '舵柄头总成、手柄上下盖、手柄加速器、急停/钥匙/升降开关、操作旋钮、液压制动总泵/分泵与转向泵',
    descEn: 'Control handles, covers, throttle accelerators, emergency/ignition switches & hydraulic brake cylinders',
    sampleImage: 'https://sc04.alicdn.com/kf/Hd630f1492b434d2e91483b2aea13b53de.png',
  },
  {
    key: '电气与电池',
    titleCn: '电气与电池',
    titleEn: 'Electrical and Batteries',
    descCn: '锂电池、铅酸牵引电池、充电机、行走/转向/提升电机、控制器、接触器、电磁制动器与声光警示车灯',
    descEn: 'Lithium & lead-acid batteries, chargers, traction/steering motors, controllers, contactors & lights',
    sampleImage: 'https://sc04.alicdn.com/kf/H805d8a2c5ea34555bcd1f36ee28e586dD.png',
  },
  {
    key: '整机设备',
    titleCn: '搬运整机设备',
    titleEn: 'Complete Machines',
    descCn: '电动/内燃叉车、全电动堆高车、托盘搬运车、剪叉升降平台、油桶搬运车、平板手推车与仓储货架',
    descEn: 'Forklifts, electric stackers, pallet trucks, scissor lift tables, drum handlers, carts & shelving',
    sampleImage: 'https://sc04.alicdn.com/kf/Adf5be82c75084677af88e12bcc839821q.png',
  },
]

export const GOVERNED_VEHICLES = [
  {
    key: '搬运车',
    titleCn: '手动托盘车',
    titleEn: 'Manual Pallet Truck',
    descCn: '手动液压搬运车、不锈钢平板手推车、油桶搬运车及木制搬运小车',
    descEn: 'Manual hydraulic pallet jacks, platform trolleys, drum carts & dollies',
    sampleImage: 'https://sc04.alicdn.com/kf/H54661a992d2e4b0c82e69eb8f04473a2t.png',
  },
  {
    key: '电动托盘车',
    titleCn: '电动托盘车',
    titleEn: 'Electric Pallet Truck',
    descCn: '全电动/半电动托盘搬运车（地牛）整机及专用电池、承重轮、舵柄配件',
    descEn: 'Electric pallet trucks (CBD series) & dedicated spare parts',
    sampleImage: 'https://sc04.alicdn.com/kf/Ad6a3840e91d843f593a12f967ab8e47cm.png',
  },
  {
    key: '电动堆高车',
    titleCn: '电动堆高车',
    titleEn: 'Electric Stacker',
    descCn: '步行式/站驾式全电动堆高车、半电动/手动液压堆高车及门架轴承配件',
    descEn: 'Walkie/stand-on electric stackers, manual stackers & mast parts',
    sampleImage: 'https://sc04.alicdn.com/kf/H3e43ebc5d7604540aa8e88fa7cda9e77O.png',
  },
  {
    key: '高空作业车',
    titleCn: '升降平台与高空车',
    titleEn: 'Lift Table & Aerial',
    descCn: '移动剪叉式高空作业平台、电动/手动液压升降平台车、蜘蛛吊与真空吸盘吊',
    descEn: 'Mobile scissor lifts, hydraulic lift tables, spider cranes & vacuum lifters',
    sampleImage: 'https://sc04.alicdn.com/kf/H29780b951aa24338b95e4d5550cc069eQ.png',
  },
  {
    key: '叉车',
    titleCn: '平衡重与前移式叉车',
    titleEn: 'Counterbalance & Reach Forklift',
    descCn: '电动/内燃平衡重叉车、前移式叉车、三向窄巷道叉车及通用叉车配件',
    descEn: 'Counterbalance, reach trucks, VNA forklifts & compatible parts',
    sampleImage: 'https://sc04.alicdn.com/kf/Heff91a1c0823403fafe955ce9ddef9dck.png',
  },
]

/**
 * 识别商品适用车型（参考匹配 · 从商品标题提取，区分整机与配件语境）
 */
export function inferGovernedVehicles(title = '') {
  const t = String(title || '')
  const matched = []

  // 1. 叉车（平衡重/前移式/通用叉车，含 CPCD/CPDA/FB/FD 系列型号及意大利语 muletto）
  if (
    /\b(forklifts?|fork lift|reach truck|counterbalance|counterbalanced|muletto)\b/i.test(t) ||
    /\b(cpcd|cpda|fb10|fb15|fb20|fb25|fb30|fd20|fd30|fd40|5fbr|7fbr|6fb|8fb)[a-z0-9-]*\b/i.test(t)
  ) {
    matched.push('叉车')
  }

  // 2. 电动托盘车（含 CBD15/18/20、EPL153、MT15、EP15、ET153、SL15/20 等锂电地牛型号及 transpallet）
  if (
    /\b(electric pallet|powered pallet|pallet truck|pallet jack|pallet lifter|transpallet)\b/i.test(t) ||
    /\b(cbd15|cbd18|cbd20|epl15|mt15|ep15|et15|sl15|sl20)[a-z0-9-]*\b/i.test(t)
  ) {
    matched.push('电动托盘车')
  }

  // 3. 电动堆高车 / 堆高车（含 CDD/CDDC/CPDB/CPDW/BDD/CTY 系列及 Cantilever Lifter / Mobile Lift Truck）
  if (
    /\b(stackers?|cantilever.*lifter|mobile lift truck|portable.*lift truck)\b/i.test(t) ||
    /\b(cdd10|cdd15|cdd20|cddc15|cpdb15|cpdw12|bdd10|bdd15|bdd20|cty-1)[a-z0-9-]*\b/i.test(t)
  ) {
    matched.push('电动堆高车')
  }

  // 4. 搬运车（手动托盘车 / 平板手推车 / 油桶车 / 搬运小车 / 坦克搬运车）
  if (
    /\b(hand truck|hand cart|handcart|platform trolley|platform cart|folding.*trolley|flatbed|moving dolly|wooden dolly|silent dolly|2 wheel dolly|drum handler|drum trolley|drum lifting|drum dumper|roll handler|tank transporter|tank cart|manual.*pallet|hand pallet|tiger car|wheelbarrow)\b/i.test(t)
  ) {
    matched.push('搬运车')
  }

  // 5. 高空作业车 / 升降平台（含剪叉升降桌 Lifting Table、GTJZ 系列、移动登车桥、车间吊机）
  if (
    /\b(aerial work|boom lift|scissor lift|lift table|lifting table|lift platform|lifting platform|lift cart|spider crane|crawler crane|mobile crane|lifting hoist|vacuum lifter|yard ramp|boarding bridge|loading ramp)\b/i.test(t) ||
    /\b(gtjz)[a-z0-9-]*\b/i.test(t)
  ) {
    matched.push('高空作业车')
  }

  return matched
}

/**
 * 对单条 CSV 商品执行分类治理，返回治理后的主分类、子分类、英文分类名、是否发生纠偏及纠偏原因
 */
export function governProductCategory(row) {
  const sku = String(row['SKU'] || '').trim()
  const name = String(row['Name'] || '').trim()
  const rawCategory = String(row['Categories'] || '').trim()
  const rawGroup = (rawCategory.split('>')[0] || '').trim() || '未分类'
  const price = Number(row['Regular price'] || 0)

  // 特例 1：《20261113_车型与类目真动手记录.md》明确锁定：
  // 货号 1601846520989 (TZ09-D075) 实为驱动轮总成，标题后半段串入了手柄加速器 ET153 的词，分类保持「轮系 > 驱动轮」
  if (sku === '1601846520989' || /tz09-d075/i.test(name)) {
    return {
      group: '轮系',
      groupEn: 'Wheels and Castors',
      subCategory: '驱动轮 (Drive Wheels)',
      rawCategory: rawCategory || '未分类',
      rawGroup,
      isGoverned: false,
      governanceRule: '规则1&3（11-13已核定）',
      governanceReason: '驱动轮总成 TZ09-D075 保持在「轮系 > 驱动轮」（标题串入手柄加速器词，分类无误）',
    }
  }

  // 特例 2：货号 1601826181414 (Accs for Everlift: mute Beacon Whl, gold Rubber Whl...) 原 CSV 误挂「整机设备」
  if (sku === '1601826181414') {
    return {
      group: '轮系',
      groupEn: 'Wheels and Castors',
      subCategory: '承重轮与工业脚轮 (Load Wheels & Castors)',
      rawCategory: rawCategory || '未分类',
      rawGroup,
      isGoverned: true,
      governanceRule: '规则1：配件与整机分离',
      governanceReason: '原CSV误归「整机设备」（因标题含walk Stacker/port Forklift适配词），实为橡胶轮/脚轮配件，纠偏归入「轮系」',
    }
  }

  // 剥离标题末尾 "for / fit / fits / suitable for / compatible with ..." 适配车型后缀，提取商品核心主体名词
  const coreTitle = name
    .replace(/\b(fit\s+for|fits|fit|suitable\s+for|applicable\s+to|compatible\s+with|compatible|replacement\s+for|used\s+for|spare\s+parts?\s+for|parts?\s+for|accessories\s+for)\b.*$/i, '')
    .toLowerCase()

  // 判断是否为完整整机/推车/升降台/货架/手持终端（排除配件主词）
  const hasTrueMachineStructure =
    /\b(walk-behind|walkie|self-propelled|pedestrian|standing type|standing drive|weighing forklift|ground bull|integrated rod mast|full electric pallet stacker|counterbalance|counterbalanced|narrow aisle|reach truck|3 way vna|all terrain|all-electric off-road|3-wheel electric forklift|3 wheel.*electric forklift|4 wheel electric forklift|hydraulic scissor|scissor lift|lift table|lift platform|lift cart|material stacker|forklift pallet truck|fork height|90mm fork|drum handler|drum rotator|drum trolley|roll handler|2 wheel dolly|moving dolly|wooden dolly|flatbed|platform trolley|platform cart|handcart|wheelbarrow|snow pusher|worktable|crawler crane|spider crane|vacuum lifter|storage shelf|storage shelves|tools rack|angle steel shelf|handheld pda|rfid reader|portable printer|transmission jack|manual hydraulic pallet truck|hand pallet truck|pallet mover|4400lb capacity|hydraulic side shifter|1600mm|2000mm|2500mm|3000mm|1\.6m|2\.5m|3m lift|6m lift)\b/i.test(name) &&
    !/\b(load wheel|pallet truck wheels|forklift forks|forklift fork teeth|forklift battery|lithium battery|lifepo4|lead-acid|lead acid|battery pack|battery charger|steering controller|motor controller|traction motor|steering motor)\b/i.test(coreTitle)

  if (hasTrueMachineStructure) {
    let subCategory = '叉车、堆高车与托盘搬运车'
    if (/\b(scissor lift|lift table|lift platform|lifting platform|crawler crane|spider crane|vacuum lifter|transmission jack)\b/i.test(name)) {
      subCategory = '剪叉升降平台、起重与高空设备'
    } else if (/\b(drum handler|drum rotator|drum trolley|roll handler|2 wheel dolly|moving dolly|wooden dolly|flatbed|platform trolley|platform cart|handcart|wheelbarrow|snow pusher|worktable)\b/i.test(name)) {
      subCategory = '油桶搬运车、平板手推车与工位器具'
    } else if (/\b(storage shelf|storage shelves|tools rack|angle steel shelf|handheld pda|rfid reader|portable printer)\b/i.test(name)) {
      subCategory = '工业仓储货架与仓储盘点终端'
    }
    const isGoverned = rawGroup !== '整机设备'
    return {
      group: '整机设备',
      groupEn: 'Complete Machines',
      subCategory,
      rawCategory: rawCategory || '未分类',
      rawGroup,
      isGoverned,
      governanceRule: isGoverned ? '规则1&3：整机不因标题含Wheel/Body/Handler误归配件' : '原分类正确',
      governanceReason: isGoverned
        ? `原CSV误归「${rawCategory || '未分类'}」（因标题带Wheeled/4-Wheel/Tires/Handler等词），按规则1独立使用设备纠偏归入「整机设备 > ${subCategory}」`
        : '',
    }
  }

  // 1. 动力电池与充电机（全店电池/充电机单价均 < $700）
  if (
    price < 700 &&
    (/^(24v\d+ah|48v\d+ah|25\.6v\s*\d+ah|6-evf-|lithium battery|forklift battery)/i.test(sku) ||
      /\b(24v\s*\d+ah|48v\s*\d+ah|12v\s*\d+ah|25\.6v\s*\d+ah|lithium[- ]ion battery|lifepo4|lead[- ]acid|traction battery|storage battery|motive battery|forklift battery|battery pack|battery charger|li-on battery)\b/i.test(name))
  ) {
    const isCharger = /\bcharger\b/i.test(name)
    const subCategory = isCharger ? '叉车充电机 (Battery Chargers)' : '锂电池与铅酸牵引电池 (Traction Batteries)'
    return {
      group: '电气与电池',
      groupEn: 'Electrical and Batteries',
      subCategory,
      rawCategory: rawCategory || '未分类',
      rawGroup,
      isGoverned: true,
      governanceRule: '规则3&4：新增「电气与电池」大类',
      governanceReason: `原CSV误归「${rawCategory || '未分类'}」（如Plastic Body误归车身、Sealed Battery误归密封件包），按规则4归入「电气与电池 > ${subCategory}」`,
    }
  }

  // 2. 电机、控制器、接触器、电磁制动器与车灯警示灯
  if (
    /\b(traction motor|drive motor|walking motor|steering motor|lifting motor|motor controller|speed controller|steering controller|pallet truck controller|hydraulic pump contactor|electromagnetic brake|drive assembly traction motor|core motor and pump|instrument access|module 48v 400a)\b/i.test(name) ||
    /\b(warning light|work light|headlight|tail light|spotlights?|beacon)\b/i.test(coreTitle)
  ) {
    let subCategory = '行走/转向/提升电机 (Motors)'
    if (/\b(controller|contactor|module 48v 400a|instrument access|electromagnetic brake)\b/i.test(name)) {
      subCategory = '电控总成、接触器与电磁制动器 (Controllers & Contactors)'
    } else if (/\b(warning light|work light|headlight|tail light|spotlights?|beacon)\b/i.test(coreTitle)) {
      subCategory = '车灯与声光警示灯 (Lights & Beacons)'
    }
    return {
      group: '电气与电池',
      groupEn: 'Electrical and Batteries',
      subCategory,
      rawCategory: rawCategory || '未分类',
      rawGroup,
      isGoverned: true,
      governanceRule: '规则1&4：电气驱动与电控归入「电气与电池」',
      governanceReason: `原CSV分散在「${rawCategory || '未分类'}」，按规则4将电机、控制器、接触器、电磁刹与车灯统一归入「电气与电池 > ${subCategory}」`,
    }
  }

  // 3. 手柄总成、加速开关與液压制动总泵/分泵
  if (
    /\b(handle bottom cover|handle upper cover|control handle|steering handle arm|handle knob|handle throttle|accelerator|emergency stop|emergency key|belly push button|lift switch|ignition switch|nylon rectangular handle)\b/i.test(name) ||
    /\b(brake master cylinder|brake wheel cylinder|hydraulic brake device|brake assembly|steering hydraulic pump)\b/i.test(name)
  ) {
    const isHydBrake = /\b(brake master cylinder|brake wheel cylinder|hydraulic brake device|brake assembly|steering hydraulic pump)\b/i.test(name)
    const subCategory = isHydBrake ? '液压泵与制动总泵/分泵 (Hydraulic Pumps & Brake Cylinders)' : '手柄总成、加速器与操纵开关 (Handles & Switches)'
    const isGoverned = rawGroup !== '手柄' || rawCategory.includes('密封件包')
    return {
      group: '手柄',
      groupEn: 'Controls and Switches',
      subCategory,
      rawCategory: rawCategory || '未分类',
      rawGroup,
      isGoverned,
      governanceRule: isGoverned ? '规则1：操纵开关与液压制动件归位' : '原分类正确',
      governanceReason: isGoverned
        ? `原CSV误归「${rawCategory || '未分类'}」，按规则1归入「手柄 > ${subCategory}」`
        : '',
    }
  }

  // 4. 车身、转向车桥、转向节、拉杆销轴、护罩与货叉属具
  if (
    /\b(steering knuckle|steering hub|rear wheel steering hub|axle head wheel shell|steering axle|steering bracket|tie rod|steering rod pin|steering link|steering linkage|bellcrank|steering worm|king pin|clevis pin|flat head pin|positioning fastener|oem genuine pin|drive steering cover|brake hub|brake shoes|disc brake pads|forklift forks|forklift fork teeth|paper roll clamp|welded hook lifting rigging)\b/i.test(name)
  ) {
    let subCategory = '转向车桥、转向节与横拉杆 (Steering Axle & Knuckles)'
    if (/\b(forklift forks|forklift fork teeth|paper roll clamp|welded hook lifting rigging)\b/i.test(name)) {
      subCategory = '重型货叉、属具与吊钩 (Forks & Attachments)'
    } else if (/\b(king pin|clevis pin|flat head pin|positioning fastener|oem genuine pin|steering rod pin)\b/i.test(name)) {
      subCategory = '主销与定位销轴 (King Pins & Clevis Pins)'
    } else if (/\b(drive steering cover|brake hub|brake shoes|disc brake pads)\b/i.test(name)) {
      subCategory = '车身护罩、制动轮毂与刹车蹄片 (Guards & Brake Hubs)'
    }
    const isGoverned = rawGroup !== '车身'
    return {
      group: '车身',
      groupEn: 'Body and Frame Parts',
      subCategory,
      rawCategory: rawCategory || '未分类',
      rawGroup,
      isGoverned,
      governanceRule: isGoverned ? '规则1：转向桥/拉杆销轴/刹车件归入「车身」' : '原分类正确',
      governanceReason: isGoverned
        ? `原CSV误归「${rawCategory || '未分类'}」（如转向节/轮毂/拉杆销轴误入轮系或整机），按规则1归入「车身 > ${subCategory}」`
        : '',
    }
  }

  // 5. 轮系：承重轮、驱动轮、工业脚轮、轮胎、门架/关节轴承、输送滚筒与万向牛眼轮
  if (
    /\b(load wheels?|drive wheels?|casters?|castors?|omni wheels?|pu wheels?|nylon wheels?|rubber wheels?|replacement wheels?|replacement tires?|vacuum tyres?|atv tires?|lawn mower tires?|atv wheels?|pallet truck wheels|beacon whl|wheel carrier|conveyor rollers?|idler rollers?|conveyor drums?|pulley drums?|ball transfer unit|roller chain|mast roller bearing|mast lifting roller bearing|spherical plain bearing|deep groove ball bearing|joint bearing)\b/i.test(name)
  ) {
    let subCategory = '承重轮与工业脚轮 (Load Wheels & Castors)'
    if (/\b(drive wheels?)\b/i.test(name)) {
      subCategory = '驱动轮 (Drive Wheels)'
    } else if (/\b(bearing)\b/i.test(name)) {
      subCategory = '门架滚轮轴承与关节轴承 (Mast & Spherical Bearings)'
    } else if (/\b(conveyor rollers?|idler rollers?|conveyor drums?|pulley drums?|ball transfer unit|roller chain)\b/i.test(name)) {
      subCategory = '不锈钢输送滚筒与牛眼轮 (Conveyor Rollers & Ball Units)'
    } else if (/\b(tires?|tyres?|atv wheels?)\b/i.test(name)) {
      subCategory = '实心胎与充气轮胎 (Industrial Tires)'
    }
    const isMergedLoadWheel = rawCategory === '轮系 > 承载轮'
    const isGoverned = rawGroup !== '轮系' || isMergedLoadWheel
    return {
      group: '轮系',
      groupEn: 'Wheels and Castors',
      subCategory,
      rawCategory: rawCategory || '未分类',
      rawGroup,
      isGoverned,
      governanceRule: isMergedLoadWheel
        ? '规则5：合并同义类「承载轮」→「承重轮」'
        : isGoverned
          ? '规则1：滚筒与牛眼轮归入「轮系」'
          : '原分类正确',
      governanceReason: isMergedLoadWheel
        ? '原CSV为同义子类「轮系 > 承载轮」，按规则5统一合并至「承重轮与工业脚轮」'
        : isGoverned
          ? `原CSV为「${rawCategory || '未分类'}」（输送滚筒与万向牛眼轮漏填分类或误入整机），按规则1归入「轮系 > ${subCategory}」`
          : '',
    }
  }

  // 兜底：整机设备
  const isGoverned = rawGroup !== '整机设备'
  return {
    group: '整机设备',
    groupEn: 'Complete Machines',
    subCategory: '搬运整机、升降平台与仓储设备',
    rawCategory: rawCategory || '未分类',
    rawGroup,
    isGoverned,
    governanceRule: isGoverned ? '规则1：独立使用设备归入「整机设备」' : '原分类正确',
    governanceReason: isGoverned
      ? `原CSV为「${rawCategory || '未分类'}」，按规则1归入「整机设备」`
      : '',
  }
}

/**
 * 汇总全店 464 条商品的分类治理统计报告（供 /api/meta 与前端「分类治理方案」面板展示）
 */
export function buildGovernanceSummary(products = []) {
  const beforeCounts = {}
  const afterCounts = {}
  const subCategoryCounts = {}
  const anomalyBuckets = {
    machineInParts: {
      id: 'machineInParts',
      title: '带轮/带手柄整机误入配件类（轮系/车身/手柄）',
      rule: '规则 1 & 规则 3：标题含 Wheeled / 4-Wheel / PU Tires / Roll Handler 的整机设备必须归回「整机设备」',
      count: 0,
      examples: [],
    },
    batteryAndElectrical: {
      id: 'batteryAndElectrical',
      title: '电池、电机、电控、车灯散落各处（车身/密封件包/轮系/整机）',
      rule: '规则 3 & 规则 4：新增「电气与电池」大类，解决 Plastic Body 电池进车身、Sealed 电池进密封件包等错挂',
      count: 0,
      examples: [],
    },
    axleAndForks: {
      id: 'axleAndForks',
      title: '转向节、轮毂、横拉杆、主销误入「轮系」或「整机设备」',
      rule: '规则 1：转向车桥（Steering Knuckle/Hub）、横拉杆（Tie Rod）、主销（King Pin）属车架车桥结构，统一归「车身」',
      count: 0,
      examples: [],
    },
    unclassifiedAndRollers: {
      id: 'unclassifiedAndRollers',
      title: '9 件「未分类」空白商品与错放滚筒全部清零归位',
      rule: '规则 1 & 规则 5：8 件未分类输送滚筒/牛眼轮 + 1 件错放整机的滚筒归入「轮系」，1 件未分类手持终端 CC3 归入「整机设备」，合并「承载轮/承重轮」',
      count: 0,
      examples: [],
    },
    handleAndBrake: {
      id: 'handleAndBrake',
      title: '急停按钮、制动分泵/总泵散落在车身、轮系与密封件包',
      rule: '规则 1：急停按钮（Emergency Key）、液压制动器与制动总泵/分泵统一归入「手柄（操纵与液压制动）」',
      count: 0,
      examples: [],
    },
  }

  let governedTotal = 0

  for (const p of products) {
    beforeCounts[p.rawGroup] = (beforeCounts[p.rawGroup] || 0) + 1
    afterCounts[p.group] = (afterCounts[p.group] || 0) + 1
    const subKey = `${p.group} > ${p.subCategory}`
    subCategoryCounts[subKey] = (subCategoryCounts[subKey] || 0) + 1

    if (!p.isGoverned) continue
    governedTotal++

    const sample = {
      sku: p.sku,
      name: p.name,
      price: p.price,
      from: p.rawCategory,
      to: `${p.group} > ${p.subCategory}`,
      reason: p.governanceReason,
    }

    if (p.group === '整机设备' && p.rawGroup !== '未分类') {
      anomalyBuckets.machineInParts.count++
      if (anomalyBuckets.machineInParts.examples.length < 6) anomalyBuckets.machineInParts.examples.push(sample)
    } else if (p.group === '电气与电池') {
      anomalyBuckets.batteryAndElectrical.count++
      if (anomalyBuckets.batteryAndElectrical.examples.length < 6) anomalyBuckets.batteryAndElectrical.examples.push(sample)
    } else if (p.group === '车身') {
      anomalyBuckets.axleAndForks.count++
      if (anomalyBuckets.axleAndForks.examples.length < 6) anomalyBuckets.axleAndForks.examples.push(sample)
    } else if (p.group === '手柄') {
      anomalyBuckets.handleAndBrake.count++
      if (anomalyBuckets.handleAndBrake.examples.length < 6) anomalyBuckets.handleAndBrake.examples.push(sample)
    } else {
      anomalyBuckets.unclassifiedAndRollers.count++
      if (anomalyBuckets.unclassifiedAndRollers.examples.length < 6) anomalyBuckets.unclassifiedAndRollers.examples.push(sample)
    }
  }

  return {
    totalProducts: products.length,
    governedTotal,
    unclassifiedRemaining: afterCounts['未分类'] || 0,
    beforeCounts,
    afterCounts,
    subCategoryCounts,
    buckets: Object.values(anomalyBuckets),
  }
}
