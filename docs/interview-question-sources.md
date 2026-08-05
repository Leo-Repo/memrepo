# 面试题库参考源（卡片创作引用基准）

> 用途：制作记忆卡时，凡内容涉及「面试相关点」（考点、常见问法、面试向场景），
> 以此清单中的高质量题库/教材为准，保证问法贴近真实面试、考点不偏。
> 验证日期：2026-08-05（链接全部实测 HTTP 200）。
> 优先级：官方文档/标准 > 经典教材 > 高质量题库 > 面经。

## 一、编译器工程师（含 AI 编译器方向）

### 经典教材 / 课程
| 源 | 说明 |
|---|---|
| 龙书《编译原理》(Aho et al.) | 词法/语法/语义分析、中间代码生成，理论根基 |
| 虎书《现代编译原理》(Appel) | 后端优化、寄存器分配、垃圾回收，工程视角 |
| 鲸书《高级编译器设计与实现》(Muchnick) | 全局优化进阶（后期再看） |
| 斯坦福 CS143 Compilers (web.stanford.edu/class/cs143) | 免费课程 + 作业（手写小型编译器） |
| LLVM 官方文档 (llvm.org) + MLIR (mlir.llvm.org) | 现代编译器基础设施一手资料 |
| 中科大《编译原理》(陈意云) | 国内经典教材，考点与国内面试更贴合 |

### 题库 / 资源库
| 源 | 说明 |
|---|---|
| aalhour/awesome-compilers (GitHub ⭐9.9k) | 编译器/解释器/运行时资源精选合集 |
| BBuf/tvm_mlir_learn (GitHub ⭐2.8k) | **AI 编译器**学习资源（TVM/MLIR/LLVM 结合） |
| 牛客网 (nowcoder.com) | 各厂编译器/底层开发岗真题 + 面经（华为方舟、字节、腾讯、阿里） |

### AI 编译器方向补充（对口岗位）
- MLIR 官方教程 + LLVM 源码阅读
- TVM (tvm.apache.org)、Triton、torch.compile / XLA 推理优化
- 知识点高频考点：SSA/IR 设计、pass 管线、循环优化、自动微分、算子融合、张量布局

## 二、软件工程师（通用）

### 算法与数据结构
| 源 | 说明 |
|---|---|
| 《剑指 Offer（第 2 版）》何海涛 | 经典必刷；源码 zhedahht/CodingInterviewChinese2 (⭐5.4k) |
| LeetCode / 力扣 (leetcode.cn) | 主刷题平台，中文题解全 |
| labuladong/fucking-algorithm (⭐135k) | 算法框架讲解（套路化解题） |
| youngyangyang04/leetcode-master（代码随想录, ⭐62k） | 刷题路线 + 图解 + 视频难点剖析 |
| 《程序员面试金典》(CTCI) | 美式风格面试题 |
| HackerRank (hackerrank.com) | 国际平台，含专项技能认证 |

### 大厂题库聚合
| 源 | 说明 |
|---|---|
| CodeTop (codetop.cc) | **按公司聚合**高频题（字节/腾讯/阿里/美团/华为等），优先刷 |
| 牛客网 (nowcoder.com) | 各公司真题 + 面经 + 专项练习（含华为机试 HJ 题库） |
| 力扣企业题库（LCCN） | 企业会员题单，公司向高频题 |

### 基础八股
- CyC2018/CS-Notes (⭐185k)：操作系统/计算机网络/数据库/系统设计等面试笔记

## 三、AI 算法工程师

### 经典书籍 / 课程
| 源 | 说明 |
|---|---|
| 李航《统计学习方法》 | 传统 ML 基础（SVM/EM/CRF 等考点） |
| 周志华《机器学习》(西瓜书) + datawhalechina/pumpkin-book（南瓜书） | 理论 + 公式推导 |
| 邱锡鹏《神经网络与深度学习》(nndl.github.io) | 中文深度学习教材 |
| 花书《深度学习》(Goodfellow) | 深度学习圣经 |
| 《百面机器学习》《百面深度学习》 | 面试问答体例，直接对标面试 |

### 题库 / 仓库
| 源 | 说明 |
|---|---|
| scutan90/DeepLearning-500-questions (⭐57.5k) | 深度学习500问：数学/ML/DL/CV 问答 |
| amusi/Deep-Learning-Interview-Book (⭐8.9k) | 深度学习面试宝典（含 SLAM 等方向） |
| imhuay/sspace（原 Algorithm_Interview_Notes-Chinese） | AI 算法岗面试笔记（ML/DL/NLP/C++） |
| Kaggle (kaggle.com) | 比赛 + 数据集，实战经历背书 |

### 大模型时代（2024+ 高频）
| 源 | 说明 |
|---|---|
| amitshekhariitbhu/ai-engineering-interview-questions (⭐2.4k) | AI 工程面试 Cheat Sheet |
| llmgenai/LLMInterviewQuestions (⭐1.9k) | LLM 面试题（Top 公司实际问过） |
| Devinterview-io/llms-interview-questions (⭐1k) | LLM 面试题 + 答案 |
| KalyanKS-NLP/LLM-Interview-Questions-and-Answers-Hub (⭐1k) | 100+ LLM 面试题带答案 |

- 高频主题：Transformer/Attention 细节、RLHF/DPO、MoE、KV Cache/推理优化、RAG、Agent、多模态

## 使用规则

1. 卡片中「面试相关点」的**问法/考点**优先对标上表题库（尤其 CodeTop、牛客真题、百面系列、LLM 面试仓库）。
2. **答案内容以官方文档/教材为准**——题库只提供问法和考点，不做唯一事实来源。
3. 编译器岗无体系化公开题库 → 以教材 + LLVM/MLIR 官方文档 + 牛客面经为基准。
4. 引用来源时标注可溯源标题（如"剑指 Offer"、"CodeTop 字节高频"），不存私有 URL。
5. 大模型方向更新快，引用前先确认考点仍属于当前主流（2025-2026：Agent/RAG/推理优化权重上升）。
