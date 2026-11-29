import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// Without Vitest globals, Testing Library cannot register its automatic cleanup.
afterEach(() => cleanup());

// jsdom does not implement scrolling.
Element.prototype.scrollIntoView = () => {};

// jsdom has no ResizeObserver; the composer uses it to size the input.
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// jsdom has no FontFaceSet; the composer re-measures when fonts finish loading.
if (!("fonts" in document)) {
  Object.defineProperty(document, "fonts", { value: new EventTarget(), configurable: true });
}

// jsdom has no Web Animations API; Base UI awaits transitions with getAnimations().
Element.prototype.getAnimations ??= () => [];
