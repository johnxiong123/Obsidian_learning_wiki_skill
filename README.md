# Obsidian 学习 Wiki 构建器

这是一个面向学习型用户的 Codex Skill，用来把课程笔记、读书笔记、文章合集、课堂/播客/视频转录、PDF 摘录、学习截图等资料，整理成可复习、可追溯、可持续增厚的 Obsidian 知识卡片。

它的重点不是“把资料总结短一点”，而是帮助你建立一个长期可用的学习 Wiki：

```text
原始学习资料
-> 提取证据单元
-> 聚类成稳定知识点
-> 生成 Obsidian 概念卡/流程卡/判断卡
-> 保留来源链接
-> 检查薄卡、重复卡、断链
```

## 适合谁

- 正在整理课程、训练营、读书笔记或公开课资料的人。
- 想把零散笔记变成系统知识库的人。
- 希望每张卡片都能回链到原始资料的人。
- 使用 Obsidian，并希望保留 Markdown、本地文件和双链工作流的人。

## 它会生成什么

默认输出的是 Obsidian Markdown 知识卡片。卡片通常包含：

- 这个知识点解决什么问题
- 证据来源表
- 核心理解、框架或流程
- 来自原始资料的例子
- 如何应用到复习、写作、项目或面试
- 常见误区
- 复习自测清单
- 来源链接

它支持的卡片类型包括概念卡、流程卡、判断卡、案例卡、练习卡、地图卡，以及证据不足时的种子卡。

## 目录结构

```text
obsidian-learning-wiki-builder/
  SKILL.md
  agents/
    openai.yaml
  references/
    learning-wiki-workflow.md
    concept-card-template.md
  scripts/
    audit_obsidian_learning_wiki.py
```

## 安装

将 `obsidian-learning-wiki-builder/` 整个目录放到你的 Codex Skill 可发现目录中即可。常见方式：

```bash
mkdir -p ~/.codex/skills
cp -R obsidian-learning-wiki-builder ~/.codex/skills/
```

如果你的 Codex 或 Agent 环境使用插件目录，也可以把整个 skill 目录放入对应插件的 `skills/` 目录。关键是让系统能发现：

```text
obsidian-learning-wiki-builder/SKILL.md
```

## 使用示例

你可以这样请求：

```text
使用 $obsidian-learning-wiki-builder，把我的 Obsidian vault 里的课程资料整理成学习 Wiki。
vault: /path/to/ObsidianVault
原始资料: /path/to/ObsidianVault/课程原始资料
输出目录: 学习概念卡片
学习目标: 复习和面试表达
```

也可以更自然地说：

```text
用这个 skill 帮我把这本书的读书笔记整理成 Obsidian 概念卡，原始笔记不要动，输出到「读书知识卡片」。
```

Skill 会优先做这些事：

1. 保持原始资料只读。
2. 先读现有卡片，避免重复造卡。
3. 从原始资料中提取证据单元。
4. 按知识点聚类，而不是按章节机械总结。
5. 生成可复习、可应用、可追溯的卡片。
6. 运行审计脚本，报告薄卡、断链和缺来源等问题。

## 审计脚本

本仓库提供一个无第三方依赖的审计脚本，用来检查 Wiki 输出质量：

```bash
python3 obsidian-learning-wiki-builder/scripts/audit_obsidian_learning_wiki.py \
  --vault "/path/to/ObsidianVault" \
  --wiki-dir "学习概念卡片"
```

它会检查：

- 卡片是否太薄
- 是否缺少 YAML frontmatter
- 是否缺少 `source_notes` 或 `sources`
- 是否缺少必要小节
- Obsidian 双链是否能解析
- 图片或附件 wikilink 是否能解析
- 是否存在疑似重复标题

可选参数：

```bash
--min-words 350
--require-sections evidence,source,review
```

## 设计原则

- 原始资料是证据层，不随意改写。
- Wiki 卡片是输出层，可以持续合并、拆分、增厚。
- 卡片要服务学习者未来复习和应用，不只是服务当下总结。
- 每个重要结论都尽量能追溯回原始资料。
- 少量厚卡优先于大量薄卡。
- 避免把课件页、章节标题或转录时间戳机械变成卡片。

## 不适合做什么

- 不负责联网抓取网页。
- 不负责迁移完整 Obsidian vault。
- 不强制采用某一种卡片盒理论。
- 不自动修改认证文件、密钥、token 或私密配置。
- 不把所有资料改写成课程讲义，而是优先生成学习 Wiki 卡片。

## 推荐提交信息

如果你要把当前版本作为首个提交，可以使用：

```bash
git add .gitignore README.md obsidian-learning-wiki-builder
git commit -m "feat(skill): add obsidian learning wiki builder"
```
