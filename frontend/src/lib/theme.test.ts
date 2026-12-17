import { afterEach, describe, expect, it, vi } from "vitest";
import { applyTheme, currentTheme, setTheme } from "./theme";

function stubSystemDark(dark: boolean) {
  vi.stubGlobal("matchMedia", () => ({ matches: dark, addEventListener: vi.fn(), removeEventListener: vi.fn() }));
}

afterEach(() => {
  localStorage.clear();
  document.documentElement.classList.remove("dark");
  vi.unstubAllGlobals();
});

describe("theme", () => {
  it("defaults to system", () => {
    expect(currentTheme()).toBe("system");
  });

  it("follows the system setting when the choice is system", () => {
    stubSystemDark(true);
    applyTheme("system");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    stubSystemDark(false);
    applyTheme("system");
    expect(document.documentElement.classList.contains("dark")).toBe(false);
  });

  it("an explicit choice wins over the system and is remembered", () => {
    stubSystemDark(true);
    setTheme("light");
    expect(currentTheme()).toBe("light");
    expect(document.documentElement.classList.contains("dark")).toBe(false);
    setTheme("dark");
    expect(currentTheme()).toBe("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });

  it("choosing system forgets the explicit choice", () => {
    setTheme("dark");
    setTheme("system");
    expect(localStorage.getItem("toc.theme")).toBeNull();
    expect(currentTheme()).toBe("system");
  });
});
