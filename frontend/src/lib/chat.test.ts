import { describe, expect, it } from "vitest";
import { formatRef, lawOfRef, splitAnswer, splitComposerValue } from "./chat";

describe("splitComposerValue", () => {
  it("separates the question from @law mentions", () => {
    const { question, laws } = splitComposerValue([
      { type: "mention", id: "lgpd", label: "LGPD", trigger: "@" },
      { type: "text", text: "  posso   apagar meus dados? " },
      { type: "mention", id: "lai", label: "LAI", trigger: "@" },
      { type: "mention", id: "lgpd", label: "LGPD", trigger: "@" },
    ]);
    expect(question).toBe("posso apagar meus dados?");
    expect(laws).toEqual(["lgpd", "lai"]);
  });

  it("ignores mentions that are not known laws", () => {
    expect(splitComposerValue([{ type: "mention", id: "x", label: "X", trigger: "@" }]).laws).toEqual([]);
  });
});

describe("splitAnswer", () => {
  it("turns citations into chips, including paragraph and grouped forms", () => {
    expect(splitAnswer("Base legal [lgpd:art-7]. Recurso [lai:art-16, § 1º] e [lai:art-14, lai:art-15].")).toEqual([
      { type: "text", text: "Base legal " },
      { type: "cite", refs: ["lgpd:art-7"] },
      { type: "text", text: ". Recurso " },
      { type: "cite", refs: ["lai:art-16"] },
      { type: "text", text: " e " },
      { type: "cite", refs: ["lai:art-14", "lai:art-15"] },
      { type: "text", text: "." },
    ]);
  });

  it("keeps brackets without article refs as plain text", () => {
    expect(splitAnswer("Veja [nota].")).toEqual([{ type: "text", text: "Veja [nota]." }]);
  });
});

describe("refs", () => {
  it("formats refs for people", () => {
    expect(formatRef("lgpd:art-7")).toBe("LGPD art. 7");
    expect(formatRef("marco-civil:art-13")).toBe("Marco Civil art. 13");
    expect(formatRef("lgpd:art-55-A")).toBe("LGPD art. 55-A");
  });

  it("finds the law of a ref", () => {
    expect(lawOfRef("lai:art-11")?.number).toBe("12.527/2011");
  });
});
