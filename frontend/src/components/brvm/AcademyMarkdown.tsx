import { Fragment } from "react";

function renderInline(value: string) {
  return value.replace(/\[(.*?)\]\((.*?)\)/g, "$1").replace(/[*_`]/g, "").trim();
}

export function AcademyMarkdown({ content }: { content: string }) {
  const blocks = content
    .split(/\n\s*\n/g)
    .map((block) => block.trim())
    .filter(Boolean);

  return (
    <div className="space-y-5 text-[15px] leading-7 text-foreground/90">
      {blocks.map((block, index) => {
        if (block.startsWith("## ")) {
          return (
            <h2 key={index} className="font-display text-2xl font-semibold text-foreground">
              {renderInline(block.slice(3))}
            </h2>
          );
        }

        if (block.startsWith("### ")) {
          return (
            <h3 key={index} className="font-display text-xl font-semibold text-foreground">
              {renderInline(block.slice(4))}
            </h3>
          );
        }

        const lines = block.split("\n").map((line) => line.trim()).filter(Boolean);
        if (lines.every((line) => line.startsWith("- "))) {
          return (
            <ul key={index} className="space-y-2 rounded-2xl border bg-secondary/35 p-5 text-sm text-foreground/90">
              {lines.map((line, lineIndex) => (
                <li key={lineIndex} className="flex gap-3">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-primary" />
                  <span>{renderInline(line.slice(2))}</span>
                </li>
              ))}
            </ul>
          );
        }

        return (
          <p key={index}>
            {lines.map((line, lineIndex) => (
              <Fragment key={lineIndex}>
                {renderInline(line)}
                {lineIndex < lines.length - 1 ? <br /> : null}
              </Fragment>
            ))}
          </p>
        );
      })}
    </div>
  );
}
