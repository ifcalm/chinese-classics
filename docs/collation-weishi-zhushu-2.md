# 唯识历代注疏续收四部对校记录

2026-12-22 · [校勘总录](collation-log.md) · [唯识历代注疏](../base-data/buddha/weishi/zhushu/)

本批独立收录四部，共 28 篇、636,598 个汉字。统计含分题、夹注、序和附录，组字式只计其中的汉字，缺字符号不计。颂文按原书引文顺序排为 310 段、524 行，段数包含逐句引文和半颂。颂与颂、引颂与注文之间空一行，不另加颂号。疏文中解释原论次第的文字照录。

| 书名 | 篇数 | 汉字 | 颂文段数 | 颂文行数 | CBETA 底本 |
|---|---:|---:|---:|---:|---|
| [解深密经疏](../base-data/buddha/weishi/zhushu/jie-shen-mi-jing-shu/) | 9 | 306,992 | 175 | 314 | [X21n0369](https://github.com/cbeta-org/xml-p5/blob/master/X/X21/X21n0369.xml) |
| [瑜伽师地论略纂](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/) | 16 | 312,410 | 69 | 127 | [T43n1829](https://github.com/cbeta-org/xml-p5/blob/master/T/T43/T43n1829.xml) |
| [观所缘论释](../base-data/buddha/weishi/zhushu/guan-suo-yuan-lun-shi.md) | 1 | 4,246 | 2 | 3 | [T31n1625](https://github.com/cbeta-org/xml-p5/blob/master/T/T31/T31n1625.xml) |
| [八识规矩补注](../base-data/buddha/weishi/zhushu/ba-shi-gui-ju-bu-zhu/) | 2 | 12,950 | 64 | 80 | [T45n1865](https://github.com/cbeta-org/xml-p5/blob/master/T/T45/T45n1865.xml) |

## 校勘范围

- 《解深密经疏》用《卍新纂大日本续藏经》与东国大学《韩国佛教全书》H0003 的汉文逐卷对读。后者所据也是续藏经，另有编校说明和据藏文复原的段落。将两边的夹注和校记分开后比对正文，遇引颂再查[《解深密经》](../base-data/buddha/weishi/suoyi/jie-shen-mi-jing/)及所引论书。
- 另三部逐卷对读 CBETA 与东京大学 SAT。两者同属《大正藏》系统，异读另查 CBETA 所列校本。金藏乙本、思溪乙本的读法取自校记。只有《观所缘论释》另做了《高丽大藏经》全卷对读和版片抽核。
- 校对时按卷连接原文，保留两边的行号以便回查。先归并常见异体、去除版面符号和标点，再比较连续汉字。下表的差异段数取自校订前的电子文本，包含字形、缺字图片、分题和复原段落。录入时保留底本用字，本文列出改字及重点异读。整理后另逐卷回比 XML 的标题、正文、偈颂及夹注，核对增删和次序。

## 解深密经疏

据现存汉文九卷。卷首目次注明卷十已逸，卷九已入〈如来成所作事品〉，卷末附记为「經文未竟，宜有次疏，惜哉！此本罄于第九卷，後學須尋而全備焉。」目录与这条附记不作疏文重录。卷八卷首作「解深經疏」，据卷尾及 H0003 统一题名。

[卷八](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_008)地波罗蜜多品题下，X21 0356a22 校记明言疏文缺失。H0003 第 375 页注 2 说明括起的文字由稻叶正就依藏译复原。此处从「或可止觀略故先說」起录。[H0003 卷十](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_010)标为复原本，另有[观空还译的补篇](https://archive2.cbeta.org/cn/node/6529)，均未拼入九卷正文。

### 三处校改

| 底本页栏行 | 底本 | 本次取文 | 依据 |
|---|---|---|---|
| 0211c03 | 復違如正智論 | 復違如是正智論 | [H0003 卷二](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_002) 0177c22–23、同卷疏文 0213a20 复引及[《解深密经》卷一](../base-data/buddha/weishi/suoyi/jie-shen-mi-jing/jie-shen-mi-jing-001.md)均有「是」。 |
| 0228c18–19 | 亦由麤重善，縛雙修止觀 | 亦由麤重縛，善雙修止觀 | H0003 0201b18 校注 252、253 指出二字倒置。[《瑜伽师地论》卷五十九](../base-data/buddha/weishi/yujia/yu-jia-shi-di-lun/yu-jia-shi-di-lun-059.md)及[T30 0628c06–07](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1579_%2C30%2C0628)可核。 |
| 0400a13 | 或有增益或有損減 | 或有增益或損減 | [H0003 卷九](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_009) 0435c03 和[《解深密经》卷四](../base-data/buddha/weishi/suoyi/jie-shen-mi-jing/jie-shen-mi-jing-004.md)均无第二个「有」。 |

疏本与经本字句不尽相同。两种疏本读法相合处，仍从疏本，如「暴流」「求免難」，未照经本统一。0302a08「長行綴𦂝」依 H0003 0301b18 将私用字转为可检索的「𦂝」。无可靠通用字形的 CB17761、CB17758、CB03602、CB17775 保留 CBETA 组字式。

### 七处缺文

两本分别以「□」「▣」标缺。原引文或校注能提供线索，但无法确定原疏逐字相同。下列拟读仅作备考。

| X21 | H0003 | 现存文字 | 对读结果 |
|---|---|---|---|
| 0201a21 | 0163c17 | 十地論第〔□〕 | 韩本注拟「二」，[《十地经论》卷二](../base-data/buddha/weishi/yujia/shi-di-jing-lun/shi-di-jing-lun-002.md)确有五怖畏一节。 |
| 0356b24 | 0376b14 | 觀世自在菩薩□□□光世音菩薩 | 两本同缺三字。 |
| 0357a02 | 0377a02 | 意樂□信及欲為體 | [无性《摄大乘论释》卷七](../base-data/buddha/weishi/yujia/she-da-cheng-lun-shi-wu-xing/she-da-cheng-lun-shi-wu-xing-007.md)有「意樂以信及欲為自體」。 |
| 0357a24 | 0377b08 | 處於□中 | 同上，原论有「處於定中」。 |
| 0357b03 | 0377b12 | 謂有下□除對治故 | 韩本注疑「下□」为「七種」。 |
| 0357c05 | 0377c23 | 分者，□□義 | 韩本注疑「分段」。 |
| 0358b08 | 0378c20 | □斷煩惱 | 韩本注疑「見」。 |

## 瑜伽师地论略纂

十六卷各依疏本分卷，卷首的「論本」标示所释原论卷次。卷八与卷九间原论卷次从三十跳至三十三，两种电子本相同。引颂仍按原注次序，卷首七颂各成一段。卷七「第三頌中分三」等属于窥基的释文。

- 0012b28「故仍依舊位住」在 SAT 排作 0012b29。该栏按连续文句核对，未增删。
- 0111b09–11 依 CBETA 所引金藏乙本，问后有「答不」，下分「不可咀嚼名甞，可咀嚼名噉」和「不可𭊹嗍名噉，可𭊹嗍名甞」。SAT 依《大正藏》原排，否定词位置不同。
- 0178b15–16 依金藏乙本校记取「二乘非是」，SAT 作「二我則是」。0186c19 同依校记取「束三界九地」，SAT 作「人來三界九地」。
- 与 SAT 比对得 129 段差异。用《大正藏》原读回代 CBETA 校字后余 100 段，其中 28 段涉及 SAT 图片字。保留底本可识别的字形，如「㴎𣕚」，不以图片占位符代字。

## 观所缘论释

[东国大学《高丽大藏经》K0625](https://kabc.dongguk.edu/content/view?dataId=ABC_IT_K0625_T_001)全卷与 CBETA 对读，另查两幅版片。归并异体后，韩方录文与 CBETA 仅余「已／己」一处。SAT 三处差异均能由《大正藏》原读回代解释。

| T31 | SAT | 本次取文 | 对校依据 |
|---|---|---|---|
| 0889c28 | 已 | 己 | [0729_a 版片](https://kabc.dongguk.edu/data/image/ABC_IT/ABC_IT_K0625/ABC_IT_K0625_017_0729_a.jpg)第 17 行，韩方录文作「已義」。上文「己之宗」与本句相应，依 CBETA 作「己義」。 |
| 0891a14 | 共 | 其 | [0731_a 版片](https://kabc.dongguk.edu/data/image/ABC_IT/ABC_IT_K0625/ABC_IT_K0625_017_0731_a.jpg)第 3 行「其十處」，与 CBETA 所列丽本、思溪乙本合。 |
| 0891a26 | 珠 | 殊 | 同版第 17 行「殊異狀故」。 |

## 八识规矩补注

卷上保留普泰自序，卷下保留〈六離合釋法式〉。按原书 43 处引文逐段核出 48 句，共 336 字，与[独立收录的《八识规矩颂》](../base-data/buddha/weishi/jichu/ba-shi-gui-ju-song.md)字序一致。十二颂之间均留空行，句间原有的注文仍在原位。

- 对读《八识规矩略说》[X55n0891](https://github.com/cbeta-org/xml-p5/blob/master/X/X55/X55n0891.xml)、《八识规矩通说》[X55n0893](https://github.com/cbeta-org/xml-p5/blob/master/X/X55/X55n0893.xml)、《八识规矩纂释》[X55n0894](https://github.com/cbeta-org/xml-p5/blob/master/X/X55/X55n0894.xml)。三本第 3、27、37 句作「徧」，后两本第 4 句作「嗔」，普泰本从「遍」「瞋」。
- SAT 的「蛆」「賎」「抂」分别对应 0471b28「䖧」、0472b19「賤」、0475c03「在」。前后两处从 CBETA 校文，中间一处保留底本字形。
- 卷上引[《大乘成业论》](../base-data/buddha/weishi/yujia/da-cheng-cheng-ye-lun.md)作「譬如潛淵魚鼓，波而自表」。据原论「譬彼潛淵魚，鼓波而自表」移逗号至「魚」后，保留疏本「如」字。

## 逐卷复核

页栏行按电子本定位。H0003 一栏以卷为单位链接，其余链接到 SAT 起页。汉字数、颂文段数与行数按本次收录文件计算。

| 书卷 | 汉字 | 颂段 | 颂行 | CBETA 页栏行 | 对校本 | 差异段 |
|---|---:|---:|---:|---|---|---:|
| [解深密经疏卷一](../base-data/buddha/weishi/zhushu/jie-shen-mi-jing-shu/jie-shen-mi-jing-shu-001.md) | 44,382 | 19 | 34 | 0171b14–0203a19 | [H0003 卷一](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_001) | 106 |
| [解深密经疏卷二](../base-data/buddha/weishi/zhushu/jie-shen-mi-jing-shu/jie-shen-mi-jing-shu-002.md) | 33,778 | 23 | 42 | 0203b01–0228c21 | [H0003 卷二](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_002) | 89 |
| [解深密经疏卷三](../base-data/buddha/weishi/zhushu/jie-shen-mi-jing-shu/jie-shen-mi-jing-shu-003.md) | 29,675 | 22 | 40 | 0229a01–0250c24 | [H0003 卷三](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_003) | 94 |
| [解深密经疏卷四](../base-data/buddha/weishi/zhushu/jie-shen-mi-jing-shu/jie-shen-mi-jing-shu-004.md) | 30,540 | 35 | 64 | 0251a01–0274b18 | [H0003 卷四](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_004) | 55 |
| [解深密经疏卷五](../base-data/buddha/weishi/zhushu/jie-shen-mi-jing-shu/jie-shen-mi-jing-shu-005.md) | 30,413 | 16 | 29 | 0274b19–0298a17 | [H0003 卷五](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_005) | 55 |
| [解深密经疏卷六](../base-data/buddha/weishi/zhushu/jie-shen-mi-jing-shu/jie-shen-mi-jing-shu-006.md) | 39,729 | 10 | 19 | 0298a18–0329a08 | [H0003 卷六](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_006) | 71 |
| [解深密经疏卷七](../base-data/buddha/weishi/zhushu/jie-shen-mi-jing-shu/jie-shen-mi-jing-shu-007.md) | 33,895 | 17 | 34 | 0329a09–0356a15 | [H0003 卷七](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_007) | 35 |
| [解深密经疏卷八](../base-data/buddha/weishi/zhushu/jie-shen-mi-jing-shu/jie-shen-mi-jing-shu-008.md) | 33,359 | 19 | 26 | 0356a16–0381b24 | [H0003 卷八](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_008) | 63 |
| [解深密经疏卷九](../base-data/buddha/weishi/zhushu/jie-shen-mi-jing-shu/jie-shen-mi-jing-shu-009.md) | 31,221 | 14 | 26 | 0381c01–0406a02 | [H0003 卷九](https://kabc.dongguk.edu/content/view?dataId=ABC_BJ_H0003_T_009) | 91 |
| [瑜伽师地论略纂卷一](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-001.md) | 24,761 | 29 | 53 | 0001a01–0018c27 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0001) | 29 |
| [瑜伽师地论略纂卷二](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-002.md) | 18,792 | 10 | 18 | 0019a01–0032c24 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0019) | 7 |
| [瑜伽师地论略纂卷三](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-003.md) | 22,968 | 3 | 6 | 0033a01–0049c13 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0033) | 4 |
| [瑜伽师地论略纂卷四](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-004.md) | 23,298 | 22 | 40 | 0049c14–0066c09 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0049) | 4 |
| [瑜伽师地论略纂卷五](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-005.md) | 25,180 | 1 | 2 | 0066c10–0084c06 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0066) | 6 |
| [瑜伽师地论略纂卷六](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-006.md) | 15,156 | 0 | 0 | 0084c07–0096a04 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0084) | 3 |
| [瑜伽师地论略纂卷七](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-007.md) | 18,057 | 1 | 2 | 0096a05–0109b08 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0096) | 10 |
| [瑜伽师地论略纂卷八](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-008.md) | 13,071 | 0 | 0 | 0109b09–0119b20 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0109) | 21 |
| [瑜伽师地论略纂卷九](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-009.md) | 12,571 | 0 | 0 | 0119b21–0128b28 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0119) | 4 |
| [瑜伽师地论略纂卷十](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-010.md) | 13,600 | 0 | 0 | 0128c01–0138b09 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0128) | 4 |
| [瑜伽师地论略纂卷十一](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-011.md) | 18,613 | 0 | 0 | 0138b10–0152a16 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0138) | 4 |
| [瑜伽师地论略纂卷十二](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-012.md) | 21,996 | 2 | 4 | 0152a17–0168b05 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0152) | 3 |
| [瑜伽师地论略纂卷十三](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-013.md) | 30,125 | 0 | 0 | 0168b06–0189b04 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0168) | 14 |
| [瑜伽师地论略纂卷十四](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-014.md) | 20,636 | 0 | 0 | 0189b05–0204a01 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0189) | 4 |
| [瑜伽师地论略纂卷十五](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-015.md) | 21,790 | 1 | 2 | 0204a02–0219c14 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0204) | 11 |
| [瑜伽师地论略纂卷十六](../base-data/buddha/weishi/zhushu/yu-jia-shi-di-lun-lue-zuan/yu-jia-shi-di-lun-lue-zuan-016.md) | 11,796 | 0 | 0 | 0219c15–0228b05 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1829_%2C43%2C0219) | 1 |
| [观所缘论释](../base-data/buddha/weishi/zhushu/guan-suo-yuan-lun-shi.md) | 4,246 | 2 | 3 | 0889a12–0892a11 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1625_%2C31%2C0889) | 3 |
| [八识规矩补注卷上](../base-data/buddha/weishi/zhushu/ba-shi-gui-ju-bu-zhu/ba-shi-gui-ju-bu-zhu-001.md) | 7,488 | 27 | 31 | 0467c13–0472c13 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1865_%2C45%2C0467) | 2 |
| [八识规矩补注卷下](../base-data/buddha/weishi/zhushu/ba-shi-gui-ju-bu-zhu/ba-shi-gui-ju-bu-zhu-002.md) | 5,462 | 37 | 49 | 0472c14–0476b29 | [SAT](https://21dzk.l.u-tokyo.ac.jp/SAT/ddb-sat2.php?mode=detail&nonum=1&useid=1865_%2C45%2C0472) | 1 |

## 略纂卷末校写题记

以下十则为底本所附的后世校写记录，单列于此。
- 卷一　旹享保六（辛丑）十二月十六日一交加麁點畢沙門高範（胎生六十七法﨟五十五）
- 卷二　旹享保七年（壬寅）正月二十九日交合并加麁點畢沙門高範（五十六夏胎生六十八歲）
- 卷三　時享保七年壬寅九月十四日一交畢沙門高範胎生六十八歲
- 卷四　時享保七年（壬寅）十月九日加點一校了沙門高範（六十八歲）
- 卷五　享保八年（癸卯）正月十三日一交畢沙門高範（六十九歲）
- 卷六　享保八年（癸卯）二月十四日一交畢沙門高範（胎生六十九）
- 卷七　享保八年（癸卯）四月十二日一交加點畢沙門高範（胎生六十九歲）
- 卷八　旹享保八年（癸卯）五月十四日一交加點畢沙門高範（六十九）
- 卷九　寫本云享保七（壬寅）年正月九日以本談義屋本令一校了（云云）旹享保八年（癸卯）五月廿二日一交加點畢沙門高範（胎生六十九）
- 卷十一　時享保八年癸卯七月八日此卷一校加點畢沙門高範（享年六十九）

## 所用 XML 文件指纹

以下为本次对校时下载的原文件 SHA-256。

~~~text
ca789d831b0d67acdfda068d919022fa5ae636532155e6015d43d7d71f0c6705  X21n0369.xml
e38ba7c5e7b303f9360d18dfdab7d365870a0ea4047d370698eb21cf0ee6e977  T43n1829.xml
894813c83c556fe8e8ffe38f566b502af102864dbfe46074d1dd2621954b0f50  T31n1625.xml
300106784f9d7ad43d48a56981d0b683e09590517e4d146cd466a4827871c5a5  T45n1865.xml
53a883a28ab1dbf6a36154e81c0a26e6104e1177b6ad1920ff798baf4f5a3770  X55n0891.xml
428d0b0b56922cbc0e5266e2b94ff969d07d2bd2420dbb74026beef8fd1600fc  X55n0893.xml
1510061de364c157d691dbba00b2cd60db1e42d71f176cf19f2ce72b4c45b07f  X55n0894.xml
~~~
