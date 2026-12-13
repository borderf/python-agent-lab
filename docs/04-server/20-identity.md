# 20　两个浏览器为什么看到不同的按钮

用普通窗口和独立的隐私窗口打开同一个地址。假设蓝晒还剩一席，先在普通窗口报名，再去隐私窗口点刷新。一个窗口显示“取消报名”，另一个却显示“已满”。两个数字都为零，两个按钮都合理。

## 从响应头找到线索

首次请求列表时，服务器在响应里加 Set-Cookie。浏览器保存后，下一次同站请求会带上 Cookie。可以在开发者工具 Application 或 Storage 中看到 weekend_id。只观察字段，不复制真实值到笔记、截图或日志。

```python
token = request.cookies.get("weekend_id")
if not token:
    token = secrets.token_urlsafe(32)
    response.set_cookie("weekend_id", token, httponly=True, samesite="strict",
                        secure=os.getenv("HTTPS_ONLY") == "1", max_age=604800)
response.headers["Cache-Control"] = "no-store"
```

没有凭证时生成一段随机字符串。604800 是七天的秒数。HttpOnly 限制网页脚本直接读取，SameSite 控制跨站请求中的携带行为，Secure 使其只经安全连接发送。这里为本机 HTTP 演示留了开关，正式 HTTPS 环境应启用。关于这些属性可以对照 [OWASP 的会话管理说明](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)。

服务器用 `hashlib.sha256(token.encode()).hexdigest()` 得出标识，再和报名记录匹配。随机值相同就得到相同摘要。数据库无需直接保存明文浏览器凭证。缓存控制 no-store 用于带有个人状态的活动列表。

## 发一次会被拒绝的请求

在活动页的开发者工具 Console 里运行以下代码。只对自己的本机教学服务做实验。

```js
fetch("/api/bookings/draw", {method: "PUT"})
  .then(response => console.log(response.status))
```

浏览器会带凭证，结果仍是 403。服务要求修改状态的请求带上 `X-Weekend: 1`，页面里的报名按钮会发送它。普通跨站表单无法随意添加自定义头。这个做法依赖服务不向陌生来源开放带凭证跨域请求，详见 [OWASP 的 CSRF 防护说明](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)。公开常量不能证明一个人是谁。

## 把教学限制说给用户听

同一浏览器的两个普通标签页通常共享凭证。更换设备、清除 Cookie 或过期后，原报名仍然占位，新凭证却无权取消。演示项目没有账户恢复、真实身份校验或防止一人多次换浏览器占位的能力。因此它只适合虚构活动。请在原窗口先取消本课报名，再关闭隐私窗口。

## 练习

把测试分成三组，缺 Cookie、缺操作头、两者都有。写出三次结果，并解释凭证过期是否就能把座位算回去。

<details>
<summary>做完再看参考解法</summary>

在全新测试客户端上先尝试带头提交，再用列表接口建立会话。

```python
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from weekend.main import create_app

with TemporaryDirectory() as folder:
    with TestClient(create_app(Path(folder) / "lab.db")) as c:
        path = "/api/bookings/draw"
        headers = {"X-Weekend": "1"}
        print(c.put(path, headers=headers).status_code)
        c.get("/api/events")
        print(c.put(path).status_code)
        print(c.put(path, headers=headers).status_code)
```

应得到 403、403、200。把代码保存到仓库根目录的临时 py 文件运行。凭证过期只影响浏览器，报名表里没有过期时间。若要自动释放，需要另外设计保留时长、提醒和过期处理流程。

</details>
