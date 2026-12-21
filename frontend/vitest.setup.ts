import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

if (typeof Element !== "undefined" && !Element.prototype.scrollIntoView) {
  Element.prototype.scrollIntoView = vi.fn();
}

if (typeof navigator !== "undefined" && !navigator.clipboard) {
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    value: {
      writeText: vi.fn().mockResolvedValue(undefined),
    },
  });
}

if (typeof window !== "undefined") {
  class ResizeObserverMock {
    private callback: ResizeObserverCallback;
    constructor(callback: ResizeObserverCallback) {
      this.callback = callback;
    }
    observe(target: Element) {
      this.callback(
        [
          {
            target,
            contentRect: {
              width: 640,
              height: 360,
              top: 0,
              left: 0,
              bottom: 360,
              right: 640,
              x: 0,
              y: 0,
              toJSON: () => ({}),
            },
            borderBoxSize: [],
            contentBoxSize: [],
            devicePixelContentBoxSize: [],
          } as ResizeObserverEntry,
        ],
        this,
      );
    }
    unobserve() {}
    disconnect() {}
  }

  if (!window.ResizeObserver) {
    window.ResizeObserver = ResizeObserverMock;
  }

  if (!window.DOMMatrixReadOnly) {
    // Minimal DOMMatrixReadOnly polyfill for React Flow pan/zoom transform math in jsdom
    class DOMMatrixReadOnlyMock {
      m22 = 1;
      constructor(transform?: string) {
        if (transform && transform.includes("scale(")) {
          const match = /scale\(([^)]+)\)/.exec(transform);
          if (match) {
            this.m22 = Number.parseFloat(match[1]) || 1;
          }
        }
      }
    }
    window.DOMMatrixReadOnly =
      DOMMatrixReadOnlyMock as unknown as typeof DOMMatrixReadOnly;
  }
}
