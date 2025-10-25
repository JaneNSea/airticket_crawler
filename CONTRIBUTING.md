# 贡献指南

感谢您对智能航班查询系统的关注！如果您想为项目做出贡献，请遵循以下步骤：

## 开发流程

1. Fork 本仓库
2. 创建您的特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交您的更改 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建一个 Pull Request

## 代码风格

- 遵循 PEP 8 Python 代码风格指南
- 使用有意义的变量名和函数名
- 为函数和类添加适当的注释
- 尽可能使用类型注解

## 添加新的爬虫

如果您想添加新的航班网站爬虫：

1. 创建一个新的 Python 文件，命名格式为 `{网站名}-crawler.py`
2. 实现标准爬取接口：
   - `get_flights(origin, dest, date)` 函数
   - 返回标准格式的航班数据列表
3. 在 `flight_gui.py` 中导入并注册新爬虫

## 测试

- 为新功能添加适当的测试
- 确保现有测试通过
- 测试覆盖率应尽可能高

## 提交 Bug

如果您发现了 bug，请创建一个 issue 并包含以下信息：

- 问题的详细描述
- 重现步骤
- 预期行为
- 截图（如果适用）
- 环境信息（操作系统、Python 版本等）

## 功能请求

如果您有新功能的想法，也请创建一个 issue 描述您的需求和使用场景。

感谢您的贡献！
