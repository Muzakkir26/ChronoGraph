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
      const width = target.classList?.contains("react-flow__node") ? 192 : 640;
      const height = target.classList?.contains("react-flow__node") ? 72 : 360;
      const entry = {
        target,
        contentRect: {
          width,
          height,
          top: 0,
          left: 0,
          bottom: height,
          right: width,
          x: 0,
          y: 0,
          toJSON: () => ({}),
        },
        borderBoxSize: [],
        contentBoxSize: [],
        devicePixelContentBoxSize: [],
      } as ResizeObserverEntry;
      // Defer delivery until parent effects finish mounting refs (e.g. React Flow domNode).
      queueMicrotask(() => {
        this.callback([entry], this);
      });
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

  // Provide non-zero layout metrics so @xyflow/react measures nodes, handles, and edges in jsdom.
  Object.defineProperties(HTMLElement.prototype, {
    offsetWidth: {
      configurable: true,
      get(this: HTMLElement) {
        if (this.classList?.contains("react-flow__handle")) return 10;
        if (this.classList?.contains("react-flow__node")) return 192;
        return 640;
      },
    },
    offsetHeight: {
      configurable: true,
      get(this: HTMLElement) {
        if (this.classList?.contains("react-flow__handle")) return 10;
        if (this.classList?.contains("react-flow__node")) return 72;
        return 360;
      },
    },
  });

  const originalGetBoundingClientRect =
    HTMLElement.prototype.getBoundingClientRect;
  HTMLElement.prototype.getBoundingClientRect = function (this: HTMLElement) {
    if (this.classList?.contains("react-flow__handle")) {
      const isSource = this.classList.contains("source");
      const left = isSource ? 187 : -5;
      return {
        x: left,
        y: 31,
        left,
        top: 31,
        right: left + 10,
        bottom: 41,
        width: 10,
        height: 10,
        toJSON: () => ({}),
      } as DOMRect;
    }
    if (this.classList?.contains("react-flow__node")) {
      return {
        x: 0,
        y: 0,
        left: 0,
        top: 0,
        right: 192,
        bottom: 72,
        width: 192,
        height: 72,
        toJSON: () => ({}),
      } as DOMRect;
    }
    if (
      this.classList?.contains("react-flow") ||
      this.classList?.contains("react-flow__pane")
    ) {
      return {
        x: 0,
        y: 0,
        left: 0,
        top: 0,
        right: 640,
        bottom: 360,
        width: 640,
        height: 360,
        toJSON: () => ({}),
      } as DOMRect;
    }
    return originalGetBoundingClientRect.call(this);
  };
}
