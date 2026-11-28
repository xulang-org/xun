# @xulang-org/xun

Parser and encoder for [XUN](https://github.com/xulang-org/xun) (X Unquoted Notation).

```bash
npm install @xulang-org/xun
```

```js
import { readFileSync, writeFileSync } from "node:fs";
import { parse, encode } from "@xulang-org/xun";

// Parse
const doc = parse(readFileSync("config.xun", "utf8"));

// Encode
const text = encode(doc);
writeFileSync("output.xun", text, "utf8");
```
