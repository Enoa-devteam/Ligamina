import assert from "node:assert/strict";
import { once } from "node:events";
import test from "node:test";
import { Context } from "@koishijs/core";
import Server from "@cordisjs/plugin-server";

test("the Koishi server parses request bodies with the maintained koa-body override", async () => {
  const app = new Context({});
  app.plugin(Server, { port: 0 });
  app.server.post("/echo", (ctx) => { ctx.body = ctx.request.body; });
  // port: 0 disables the plugin's automatic listener. Bind an ephemeral loopback
  // port explicitly so this regression never reserves a shared service port.
  const http = app.server._http;
  try {
    await app.start();
    http.listen(0, "127.0.0.1");
    await once(http, "listening");
    const url = `http://127.0.0.1:${http.address().port}/echo`;
    const json = await fetch(url, {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ message: "你好", values: [1, 2] }),
    });
    assert.equal(json.status, 200);
    assert.deepEqual(await json.json(), { message: "你好", values: [1, 2] });

    const form = await fetch(url, {
      method: "POST", body: new URLSearchParams({ message: "hello world" }),
    });
    assert.equal(form.status, 200);
    assert.deepEqual(await form.json(), { message: "hello world" });

    const fields = new FormData();
    fields.set("message", "multipart value");
    const multipart = await fetch(url, { method: "POST", body: fields });
    assert.equal(multipart.status, 200);
    assert.deepEqual(await multipart.json(), { message: "multipart value" });
  } finally {
    await app.stop();
    http.closeAllConnections();
    if (http.listening) await new Promise((resolve) => http.close(resolve));
  }
});
