# 史部第十五轮校勘

2026-12-31 · develop · 接续[第十四轮](round14.md)。本轮直接沿用第十四轮修订后的全量扫描，写入前重新核对两书指纹。

《旧唐书》《明史》原有的 6 个私用码已逐处处理。前者恢复 3 个可编码汉字，后者以 3 种构字描述保留原字形，另补回正文中漏掉的熊氏名。两书共修订 6 卷、7 处。**《明史》仍有 3 种字形、4 个位置等待核实正式单字编码。**

[逐处校改与来源](round15.json) · [史部余项汇总](pending-round15.md) · [修订后逐书清单](inventory-round15.md) · [修订前逐书清单](inventory-round14.md)

| 范围 | 正文篇数 | 修订前汉字 | 修订后汉字 | 原私用字 | 现私用字 |
|---|---:|---:|---:|---:|---:|
| 旧唐书 | 200 | 1,969,840 | 1,969,843 | 3 | 0 |
| 明史 | 332 | 2,892,925 | 2,892,930 | 3 | 0 |
| 史部 48 部书 | 7,765 | 34,281,343 | 34,281,351 | 25 | 19 |

汉字数沿用仓库统计口径，构字描述中的两个部件分别计字。净增 8 个统计汉字，实际补入的整字脱文只有熊氏名一处。

## 《旧唐书》

- 卷十七上郭钊奏报。据[四库影印页](https://zh.wikisource.org/wiki/Page%3A%E6%96%87%E6%B7%B5%E9%96%A3%E5%9B%9B%E5%BA%AB%E5%85%A8%E6%9B%B8_0268%E5%86%8A.djvu/377)和[同卷另一录文](https://www.shidianguji.com/zh/book/NGJ89241200000288715107/chapter/1lvx1jnvfxqmi)取「蒙𥰭巔」，[《新唐书》郭钊事](https://www.shidianguji.com/zh/book/SK0724/chapter/1l9yzqo7fnn6v)同作「𥰭巔」。保留竹头，不以通行写法改名。
- 卷七十一魏徵谏封禅，据[四库本](https://zh.wikisource.org/wiki/%E8%88%8A%E5%94%90%E6%9B%B8_%28%E5%9B%9B%E5%BA%AB%E5%85%A8%E6%9B%B8%E6%9C%AC%29/%E5%8D%B7071)和[识典录文](https://www.shidianguji.com/zh/book/SK0723/chapter/1kf9v2q417a5v)补「罻羅猶密」。库内[《贞观政要》](../../../base-data/history/zhen-guan-zheng-yao/zhen-guan-zheng-yao-002.md#L99)、[《唐会要》](../../../base-data/history/tang-hui-yao/007/0001.md#L14)及[《大唐新语》](../../../base-data/history/da-tang-xin-yu/013/0003.md#L8)可互证。保留各书「而」「一」等用字差别。
- 卷一百八十六下敬羽事，据[四库本同卷](https://zh.wikisource.org/wiki/%E8%88%8A%E5%94%90%E6%9B%B8_%28%E5%9B%9B%E5%BA%AB%E5%85%A8%E6%9B%B8%E6%9C%AC%29/%E5%8D%B7186%E4%B8%8B)及[《全唐文》卷十一制书](https://zh.wikisource.org/wiki/%E5%85%A8%E5%94%90%E6%96%87/%E5%8D%B70011)取「李岊」。两处均在焦自荣后、广文进士前。库内[卷九十五](../../../base-data/history/jiu-tang-shu/091-120/jiu-tang-shu-095.md#L55)作「李屺」，[四库本卷九十五](https://zh.wikisource.org/wiki/%E8%88%8A%E5%94%90%E6%9B%B8_%28%E5%9B%9B%E5%BA%AB%E5%85%A8%E6%9B%B8%E6%9C%AC%29/%E5%8D%B7095)作「李㞯」，[《新旧唐书合钞》录文](https://www.shidianguji.com/zh/book/CADAL01026192/chapter/1l1xdzlk6gzzd)作「李𡵒」。依本卷同段和制书定字，卷九十五及此处「張夐」均不动。

## 《明史》

承接[第六轮字形记录](pending-round6.md)。沿用[《通典》卷一百五十八](../../../base-data/history/tong-dian/158/0001.md#L34)的「〔构字描述〕」体例。括号内表示一个字，⿱ 表示上下结构，⿰ 表示左右结构。表意文字小组工作集编号仅用于核对字形，不把临时码位写入正文。

- 卷二百九十四冯云路附传。[UK-30091](https://hc.jsecs.org/irg/ws2024/app/index.php?find=UK-30091)及[英国提交材料第 13 页](https://www.unicode.org/irg/docs/n2686r-UK_2024_sub_001.pdf#page=13)所示为「⿱雨川」。[《古今图书集成》](https://zh.wikisource.org/zh/%E6%AC%BD%E5%AE%9A%E5%8F%A4%E4%BB%8A%E5%9C%96%E6%9B%B8%E9%9B%86%E6%88%90/%E6%98%8E%E5%80%AB%E5%BD%99%E7%B7%A8/%E5%AE%98%E5%B8%B8%E5%85%B8/%E7%AC%AC752%E5%8D%B7)在标题和「其同邑熊……字渭公」两处均有该字。目录和正文均作「熊〔⿱雨川〕」，其后「明睿」仍是另一人。
- 卷三百九肃宁王名。[UTC-03278](https://hc.jsecs.org/irg/ws2024/app/?find=UTC-03278)为「⿰木受」，[殆知阁录文](https://daizhige.org/%E5%8F%B2%E8%97%8F/%E6%AD%A3%E5%8F%B2/%E6%98%8E%E5%8F%B2/%E5%8D%B7309.html)及[点校本](https://zh.wikisource.org/zh/%E6%98%8E%E5%8F%B2/%E5%8D%B7309)也保留木旁。「術〔⿰木受〕」为人名，后接「順義伯」。
- 卷三百十七寨名。据[UK-30405](https://hc.jsecs.org/irg/ws2024/app/index.php?find=UK-30405)和[第六轮记录的原刊位置](https://iiif.lib.harvard.edu/manifests/view/drs:428271758$25i)保留石旁「油〔⿰石窄〕」。工作集另列「榨」「醡」作不同写法，本处不换偏旁。

## 复核

1. [逐处记录](round15.json)按修订前文件列行、列、原串、新串、类型和来源键。行列含文件头，按 Unicode 码点从 1 起算。本地路径从仓库根目录起算。异读取舍 2 处、对读 1 处、构字描述 3 处、补脱 1 处。
2. 史部 8,645 个 Markdown 文件路径不变。6 卷前后 SHA-256、文件头及 7 处正逆重放一致。第七至十四轮 233 个已修文件指纹保持不变。两项史表测试及 Git 空白检查通过。
3. 临时构建 48 部、7,765 篇，目录引用、源路径、篇题和正文逐篇相符。基线仅更新两书指纹与总数。全站基线输出与上轮一致，已登记书目差异为零，唯识学 338 篇未登记，退出码为 1。
4. 各文件扫描提示未增加。方框 1,059 个、引号提示 1,097 项、括号提示 127 项，《辽史》缺表标记仍有 2 处。余 19 个私用码与前轮清单逐处相符，集中在《华阳国志》《通典》《宋史》《廿二史札记》。

下一轮建议接续[首轮补表记录](repairs.md)，先找保留原版面的底本，核对《辽史》卷四十三《闰考》和卷四十四《朔考》的缺表范围、年份和栏位。
