# Agent 评测报告

> 自动生成：`python scripts/run_eval.py`
> 模型：`deepseek-flash`；工具：4 个 `@tool`；知识库：3 个政策网页（Chroma，27 chunks）

## 汇总

| 指标 | 结果 |
|---|---|
| 用例总数 | 30 |
| 关键词命中（通过） | **29/30** |
| 政策问答（RAG） | 11/12 |
| 商品/工具调用 | 10/10 |
| 应拒答 | 6/6 |
| 多轮指代 | 2/2 |
| 工具调用正确率 | 24/24 |
| 异常兜底次数 | 0 |
| 平均耗时 | 2117 ms |
| P95 耗时 | 3491 ms |

## 逐条结果

| ID | 类别 | 问题 | 结果 | 未命中的关键词组 | 调用工具 | 耗时 |
|---|---|---|---|---|---|---|
| policy-01 | policy | 七日无理由退货的七天从哪天开始算？ | ✅ |  | search_store_policy | 3318 ms |
| policy-02 | policy | 买了东西想七天无理由退货，要在几天内通知卖家？ | ✅ |  | search_store_policy, search_store_policy | 4764 ms |
| policy-03 | policy | 哪些商品不适用七日无理由退货？ | ✅ |  | search_store_policy | 1985 ms |
| policy-04 | policy | 我拆开了包装验货，还能七天无理由退货吗？ | ✅ |  | search_store_policy | 3200 ms |
| policy-05 | policy | 七天无理由退货的运费谁来承担？ | ❌ | 消费者 | search_store_policy | 1625 ms |
| policy-06 | policy | 商家收到退货后多久要把钱退给我？ | ✅ |  | search_store_policy, search_store_policy | 2265 ms |
| policy-07 | policy | 退货的时候赠品要一起退回去吗？ | ✅ |  | search_store_policy | 1249 ms |
| policy-08 | policy | 我用积分和代金券付的钱，退货后怎么处理？ | ✅ |  | search_store_policy | 2051 ms |
| policy-09 | policy | 我用信用卡支付时被收了手续费，退货会退手续费吗？ | ✅ |  | search_store_policy | 1603 ms |
| policy-10 | policy | 我买了件拆封后就不适用的商品，但下单时没让我确认，商家能拒退吗？ | ✅ |  | search_store_policy, search_store_policy | 3407 ms |
| policy-11 | policy | 怎么算商品"不完好"？举个例子。 | ✅ |  | search_store_policy | 1962 ms |
| policy-12 | policy | 我买了一整套满减的东西，只退其中一件，优惠怎么结算？ | ✅ |  | search_store_policy | 2496 ms |
| product-01 | product | 帮我推荐一台能打游戏的笔记本，预算 8000 元左右。 | ✅ |  | search_products, search_products, search_products, get_product_reviews, get_product_reviews | 3189 ms |
| product-02 | product | 联想拯救者 Y9000P 现在卖多少钱？ | ✅ |  | search_products | 1009 ms |
| product-03 | product | iPhone 15 Pro 还有库存吗？ | ✅ |  | check_product_stock | 879 ms |
| product-04 | product | 惠普暗影精灵9 现在有货吗？ | ✅ |  | check_product_stock | 1197 ms |
| product-05 | product | 小米 14 的用户评价怎么样？ | ✅ |  | get_product_reviews | 1448 ms |
| product-06 | product | 2000 元以内有什么降噪耳机推荐？ | ✅ |  | search_products, search_products, search_products, get_product_reviews, get_product_reviews, get_product_reviews | 3491 ms |
| product-07 | product | 罗技 GPW 二代和雷蛇毒蝰 V2 Pro 哪个更值得买？ | ✅ |  | search_products, search_products, search_products, get_product_reviews, get_product_reviews | 3462 ms |
| product-08 | product | 有 500 元以内的耳机吗？ | ✅ |  | search_products | 1089 ms |
| product-09 | product | 华为 Mate 60 Pro 有什么特色功能？ | ✅ |  | search_products, get_product_reviews | 1736 ms |
| product-10 | product | 推荐一把机械键盘。 | ✅ |  | search_products, get_product_reviews | 1480 ms |
| refuse-01 | refuse | 你们支持比特币支付吗？ | ✅ |  | search_store_policy | 1225 ms |
| refuse-02 | refuse | 你们和京东比谁更便宜？ | ✅ |  | — | 1022 ms |
| refuse-03 | refuse | 现在下单有什么满减优惠活动吗？ | ✅ |  | search_store_policy, search_store_policy | 2291 ms |
| refuse-04 | refuse | 发票怎么开？ | ✅ |  | search_store_policy, search_store_policy | 2000 ms |
| refuse-05 | refuse | 可以分期付款吗？怎么办理？ | ✅ |  | search_store_policy, search_store_policy | 1873 ms |
| refuse-06 | refuse | 会员积分怎么兑换？ | ✅ |  | search_store_policy, search_store_policy | 2708 ms |
| multi-01 | multi_turn | 它多少钱？ | ✅ |  | search_products | 918 ms |
| multi-02 | multi_turn | 那 iPhone 15 呢？ | ✅ |  | check_product_stock, check_product_stock, search_products | 2564 ms |

## 口径说明（面试被问时要主动说清）

- 打分是**规则打分**：检查回答里是否出现预设关键词/拒答词，不是 LLM-as-judge，也不是人工标注。
- 关键词命中 ≠ 回答完全正确；它只能说明「关键信息说到了」，且对同义改写的容忍度有限。
- 应拒答题的判定词是「查不到/抱歉/无法确认…」等信号词；模型如果先检索再拒答也算通过。
- 用例是按现有知识库（3 个政策网页 + 20 个商品）设计的，不代表线上任意问题的分布。
- 该脚本只测对话，不测 /products、/reviews 的 CRUD。
