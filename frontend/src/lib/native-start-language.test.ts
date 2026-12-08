import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { afterEach, expect, it, vi } from "vitest";
import { TRANSLATIONS } from "../../../desktop/ui/translations.js";
import { languageOf, startLanguage, translated } from "../../../desktop/ui/language.js";

afterEach(() => {
  localStorage.clear();
  document.body.innerHTML = "";
  vi.restoreAllMocks();
});
it("recognizes supported languages without accepting a URL as a locale", () => {
  expect(languageOf("pl-PL")).toBe("pl");
  expect(languageOf("TR-tr")).toBe("tr");
  expect(languageOf("nl-BE")).toBe("nl");
  expect(languageOf("uk-UA")).toBe("uk");
  expect(languageOf("VI-vn")).toBe("vi");
  expect(languageOf("ru-RU")).toBe("ru");
  expect(languageOf("https://example.com")).toBe("en");
  expect(translated("Get started", "pl")).toBe("Zacznij");
  expect(translated(" Get started ", "pl")).toBe(" Zacznij ");
  expect(translated("Get started", "ru")).toBe("Начать");
  expect(translated("Preparing AgenticOS… 50%", "de")).toBe("AgenticOS wird vorbereitet… 50%");
  expect(translated("Welcome to AgenticOS", "nl")).toBe("Welkom bij AgenticOS");
  expect(translated("Welcome to AgenticOS", "uk")).toBe("Вітаємо в AgenticOS");
  expect(translated("Provider detail", "pl")).toBe("Provider detail");
});
it("localizes shell controls and passes the language to the native connection", async () => {
  localStorage.setItem("agenticos:start-language", "pl");
  document.body.innerHTML =
    '<select id="language"><option value="en">English</option><option value="pl">Polski</option></select><h1>Get started</h1><input placeholder="Add now or later"><div class="instance-list">Get started</div><p class="error">Get started</p>';
  const invoke = vi.fn().mockResolvedValue(undefined);
  await startLanguage(invoke);
  expect(document.documentElement.lang).toBe("pl");
  expect(document.querySelector("h1")?.textContent).toBe("Zacznij");
  expect(document.querySelector("input")?.placeholder).toBe("Dodaj teraz lub później");
  expect(document.querySelector(".instance-list")?.textContent).toBe("Get started");
  expect(document.querySelector(".error")?.textContent).toBe("Get started");
  expect(invoke).toHaveBeenCalledWith("set_onboarding_language", { language: "pl" });
});

it("uses Ukrainian system preferences in the native start", async () => {
  vi.spyOn(window.navigator, "language", "get").mockReturnValue("uk-UA");
  document.body.innerHTML =
    '<select id="language"><option value="en">English</option><option value="uk">Українська</option></select><h1>Get started</h1>';
  const invoke = vi.fn().mockResolvedValue(undefined);

  await startLanguage(invoke);

  expect(document.documentElement.lang).toBe("uk");
  expect(document.querySelector("h1")?.textContent).toBe("Почати");
  expect(invoke).toHaveBeenCalledWith("set_onboarding_language", { language: "uk" });
});

it.each(["pl", "de", "tr", "pt", "nl", "uk", "vi", "ru"] as const)(
  "translates the complete native catalog in %s",
  (locale) => {
    expect(Object.keys(TRANSLATIONS)).toHaveLength(112);
    for (const [source, translations] of Object.entries(TRANSLATIONS)) {
      const value = (translations as Record<string, string | undefined>)[locale];
      expect(value, source).toEqual(expect.any(String));
      expect(value?.trim(), source).not.toBe("");
      expect(translated(source, locale), source).toBe(value);
    }
  },
);

it("keeps Vietnamese native copy and connection language together", async () => {
  vi.spyOn(window.navigator, "language", "get").mockReturnValue("vi-VN");
  document.body.innerHTML =
    '<select id="language"><option value="en">English</option><option value="vi">Tiếng Việt</option></select><h1>Get started</h1>';
  const invoke = vi.fn().mockResolvedValue(undefined);
  await startLanguage(invoke);
  expect(document.documentElement.lang).toBe("vi");
  expect(document.querySelector("h1")?.textContent).toBe("Bắt đầu");
  expect(invoke).toHaveBeenCalledWith("set_onboarding_language", { language: "vi" });
  expect(translated("Continue setup", "vi")).toBe("Tiếp tục thiết lập");
  expect(translated("Your workspace could not start", "vi")).toBe("Không khởi động được workspace");
});

it("offers Russian in the native language picker and widget catalog", () => {
  const index = readFileSync(resolve(process.cwd(), "../desktop/ui/index.html"), "utf8");
  const widgets = JSON.parse(
    readFileSync(resolve(process.cwd(), "../desktop/widgets/Strings.json"), "utf8"),
  ) as Record<string, Record<string, string>>;

  expect(index).toContain('<option value="ru" lang="ru">Русский</option>');
  expect(widgets.ru).toEqual({
    "widget.ask": "Быстрый вопрос",
    "widget.chat": "Чат",
    "widget.inbox": "Входящие",
    "widget.activity": "Активность",
    "widget.subtitle": "Напишите, продиктуйте или позвоните агенту.",
    "widget.name": "Быстрые действия AgenticOS",
    "widget.description": "Ваши агенты в один клик.",
  });
});
