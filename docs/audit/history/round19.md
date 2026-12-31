# 史部第十九轮校勘

2026-12-31 · develop · 接续[第十八轮](round18.md)的[待核清单](pending-round18.md)。

《元史》卷五十六、五十七原有 10 段竖线文本。卷五十七每颗星的「段目」与「策數」各有栏题，分开后两卷共 15 张表、258 行、1,486 个数据格，其中 42 格留空。卷五十六校正两个「朓」字，数字及夹注不变。

[表格尺寸、行号、来源与指纹](round19.json) · [剩余 76 段](pending-round19.md) · [逐书清单（与上轮相同）](inventory-round17.md)

## 卷五十六

| 正文 | 数据行 × 列 | 核对要点 |
|---|---:|---|
| [二十四气卦候](../../../base-data/history/yuan-shi/031-060/yuan-shi-056.md#L117) | 24 × 7 | 月中节、四正卦仍在首格 |
| [日积度盈缩](../../../base-data/history/yuan-shi/031-060/yuan-shi-056.md#L160) | 24 × 7 | 冬至日积度作「空」，分秒栏留空 |
| [中积及朓朒](../../../base-data/history/yuan-shi/031-060/yuan-shi-056.md#L189) | 24 × 7 | 经分、约分合栏，冬至该格留空 |
| [陟降及日出分](../../../base-data/history/yuan-shi/031-060/yuan-shi-056.md#L427) | 24 × 6 | 保留初、末两项夹注 |
| [转定分及积度朓朒](../../../base-data/history/yuan-shi/031-060/yuan-shi-056.md#L547) | 28 × 6 | 无栏题，首行一日，末行二十八日 |

合并格内换行，去掉网页脚注锚点及空白后，两卷修订前表文、竖线分栏与维基文库点校本[卷五十六](https://zh.wikisource.org/wiki/元史_(維基文庫點校本)/卷056)、[卷五十七](https://zh.wikisource.org/wiki/元史_(維基文庫點校本)/卷057)逐行相符。

《文渊阁四库全书》第 293 册[第 150 页](https://zh.wikisource.org/wiki/Page:文淵閣四庫全書_0293冊.djvu/150)下半页从一日起排，第十六日止，[第 151 页](https://zh.wikisource.org/wiki/Page:文淵閣四庫全書_0293冊.djvu/151)上半页接十七日至二十八日。依影像保留无栏题形式。[阅读页与 Worker 共用的识别规则](../../../src/seo/render.ts)限定在《元史》内，并检查行列数、首末日、日次及疾迟、朓朒栏。

两页影像的十六日、十九日末栏均为「朒」，与[识典四库本](https://www.shidianguji.com/zh/book/SK0733/chapter/1l8yee817bvok)及[《古今图书集成》历法典第三十九卷](https://zh.wikisource.org/wiki/欽定古今圖書集成/曆象彙編/曆法典/第039卷)相符。据此将原录「朓六百二十二」「朓一千七百八十八」改为「朒六百二十二」「朒一千七百八十八」。保留十九日迟度夹注及原有校改符号。

## 卷五十七

每组前半记各段日数、度数和初行率，后半按十二策记盈缩，参看[四库本第 167 页水星表](https://zh.wikisource.org/wiki/Page:文淵閣四庫全書_0293冊.djvu/167)。两表均为五列。保留「晨留」「夕留」后三格空位、部分初行率空位及策数表中同名的两个损益率栏。

| 星 | 段目数据行 | 策数数据行 | 空格数 |
|---|---:|---:|---:|
| 木 | [14](../../../base-data/history/yuan-shi/031-060/yuan-shi-057.md#L168) | [12](../../../base-data/history/yuan-shi/031-060/yuan-shi-057.md#L185) | 8 |
| 火 | [18](../../../base-data/history/yuan-shi/031-060/yuan-shi-057.md#L218) | [12](../../../base-data/history/yuan-shi/031-060/yuan-shi-057.md#L239) | 8 |
| 土 | [12](../../../base-data/history/yuan-shi/031-060/yuan-shi-057.md#L272) | [12](../../../base-data/history/yuan-shi/031-060/yuan-shi-057.md#L287) | 8 |
| 金 | [20](../../../base-data/history/yuan-shi/031-060/yuan-shi-057.md#L322) | [12](../../../base-data/history/yuan-shi/031-060/yuan-shi-057.md#L345) | 8 |
| 水 | [10](../../../base-data/history/yuan-shi/031-060/yuan-shi-057.md#L382) | [12](../../../base-data/history/yuan-shi/031-060/yuan-shi-057.md#L395) | 8 |

## 复核

- 逐表记录中的行号含文件头，表内行列从 1 起计，行数不含栏题与分隔行。移除新增的 14 条分隔行及 5 处表间空行，回退两处校字后，两卷可逐字节还原。空格位置逐行不变。
- [史表测试](../../../scripts/audit/history-tables.test.mjs)7 项通过，React 阅读页静态输出与 Worker 的 104 张表 HTML 逐表一致。TypeScript、Vite、渲染文件 ESLint 和空白检查通过。
- 史部 48 部、7,765 篇、34,291,025 字。临时构建后目录引用、源路径、篇题和正文逐篇一致。新增扫描提示只来自分隔行。《元史》210 篇、1,621,574 字，基线仅更新汉字和原始字节指纹。全站基线输出与上轮一致，登记书目无差异，唯识学仍有 338 篇未登记，退出码为 1。
- 五处拆表使扫描段数由 175 增至 180，待核段数从 86 降至 76。《明史》卷二十五、三十二的天文历法表见[第二十轮](round20.md)。
