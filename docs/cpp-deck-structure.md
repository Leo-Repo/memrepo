# C++ Deck Structure

Treat the Markji `C++` deck as a compact knowledge base or book. The Agent should design and update the chapter structure from the C++ language-reference shape, then place each card under the matching chapter. Do not put new cards into the default chapter unless there is no better existing chapter and the user approves the fallback.

## Recommended Chapters

Use chapter names that follow the C++ language-reference structure and are stable enough for long-term review:

- `01 基础语法与程序结构`
- `02 类型、对象与值类别`
- `03 声明、作用域与链接`
- `04 初始化、生命周期与存储期`
- `05 表达式与运算符`
- `06 语句与控制流`
- `07 函数、重载与模板基础`
- `08 类、对象模型与特殊成员`
- `09 继承、多态与虚函数`
- `10 模板与泛型编程`
- `11 标准库与资源管理`
- `12 并发与内存模型`
- `13 工程实践与面试专题`

When a new C++ topic arrives, infer its chapter automatically. Examples:

- declarations, names, scope, linkage, namespace, `extern`, `static`, `thread_local`, `mutable`, `typedef`, `using` alias -> `03 声明、作用域与链接`
- initialization syntax, constructors, lifetime, temporary objects, storage duration -> `04 初始化、生命周期与存储期`
- references, pointers, arrays, cv qualification, value categories -> `02 类型、对象与值类别`

## Current Card Placement

- `名称空间`: `03 声明、作用域与链接`
- `变量声明`: `03 声明、作用域与链接`

## API Limitation

The current Markji OpenAPI exposes card creation into an existing chapter, but the public spec does not expose chapter creation, chapter rename, card move, or card deletion. Create or rename chapters in the Markji UI first, then use MemRepo to add future cards to the right chapter ID.

For existing misplaced cards, prefer one of these safe paths:

- Use Markji UI to move cards if available.
- Create the corrected card in the target chapter, then manually archive/delete the misplaced one in UI.
- Keep the original card until the API exposes a safe move/delete endpoint.
