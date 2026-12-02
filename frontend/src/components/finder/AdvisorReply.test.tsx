import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AdvisorReply } from "./AdvisorReply";

const motion = vi.hoisted(() => ({ reduced: false }));
vi.mock("motion/react", () => ({ useReducedMotion: () => motion.reduced }));

describe("validated advisor reply presentation", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    motion.reduced = false;
  });
  afterEach(() => {
    vi.useRealTimers();
  });
  const content =
    "کفشِ سبک می‌خوای؛ برای پیاده‌روی روزانه، نرمی و پنجهٔ جادار هم مهمه. 👟";

  it("reveals words progressively without altering the answer or announcing each word", () => {
    const done = vi.fn();
    const { container } = render(
      <AdvisorReply content={content} onComplete={done} />,
    );
    const visual = container.querySelector('p[aria-hidden="true"]')!;
    expect(visual.textContent).toBe("");
    expect(container.querySelector(".sr-only")?.textContent).toBe(content);
    act(() => vi.advanceTimersByTime(480));
    expect(visual.textContent!.length).toBeGreaterThan(0);
    expect(visual.textContent!.length).toBeLessThan(content.length);
    expect(done).not.toHaveBeenCalled();
    act(() => vi.advanceTimersByTime(1600));
    expect(visual.textContent).toBe(content);
    expect(done).toHaveBeenCalledTimes(1);
    expect(vi.getTimerCount()).toBe(0);
  });

  it("lets the reader skip and cancels timers when the completed reply replaces it", () => {
    const done = vi.fn();
    const { unmount } = render(
      <AdvisorReply content={content} onComplete={done} />,
    );
    fireEvent.click(screen.getByRole("button", { name: "نمایش کامل پاسخ" }));
    expect(done).toHaveBeenCalledTimes(1);
    unmount();
    act(() => vi.advanceTimersByTime(10000));
    expect(done).toHaveBeenCalledTimes(1);
    expect(vi.getTimerCount()).toBe(0);
  });

  it("shows the complete answer immediately for reduced motion", () => {
    motion.reduced = true;
    const done = vi.fn();
    const { container } = render(
      <AdvisorReply content={content} onComplete={done} />,
    );
    expect(container.querySelector('p[aria-hidden="true"]')?.textContent).toBe(
      content,
    );
    expect(screen.queryByRole("button")).toBeNull();
    expect(done).toHaveBeenCalledTimes(1);
    expect(vi.getTimerCount()).toBe(0);
  });

  it("cleans up an interrupted reply and bounds long replies to two seconds", () => {
    const done = vi.fn();
    const first = render(<AdvisorReply content={content} onComplete={done} />);
    first.unmount();
    act(() => vi.advanceTimersByTime(10000));
    expect(done).not.toHaveBeenCalled();
    render(<AdvisorReply content={content.repeat(100)} onComplete={done} />);
    act(() => vi.advanceTimersByTime(2000));
    expect(done).toHaveBeenCalledTimes(1);
    expect(vi.getTimerCount()).toBe(0);
  });
});
