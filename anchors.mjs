import GithubSlugger from "github-slugger";
import MarkdownIt from "markdown-it";
import { createInterface } from "node:readline";
const parser = new MarkdownIt({ html: true });
for await (const line of createInterface({ input: process.stdin })) {
  const slugger = new GithubSlugger();
  console.log(
    JSON.stringify(
      JSON.parse(line).map(([number, raw]) => {
        const title = parser
          .parseInline(raw, {})[0]
          .children.filter((t) => ["text", "code_inline"].includes(t.type))
          .map((t) => t.content)
          .join("");
        return [number, title, slugger.slug(title)];
      }),
    ),
  );
}
