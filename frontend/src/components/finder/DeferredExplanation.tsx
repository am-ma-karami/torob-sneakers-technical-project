import { useQuery } from "@tanstack/react-query";
import { useRef } from "react";
import { api } from "../../lib/api";
import type { GroundedResponse } from "../../lib/advisor";
import { GroundedAnswer } from "./GroundedAnswer";

export function DeferredExplanation({
  jobId,
  scope = "search",
}: {
  jobId: string;
  scope?: "search" | "advisor";
}) {
  const attempts = useRef(0);
  const job = useQuery({
    queryKey: ["explanation", scope, jobId],
    queryFn: ({ signal }) => {
      attempts.current++;
      return api<{ status: string; response?: GroundedResponse }>(
        `/${scope}/explanation/${jobId}`,
        signal,
        {},
      );
    },
    retry: false,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
    refetchInterval: (query) =>
      query.state.data?.status === "running" && attempts.current < 30
        ? 3000
        : false,
  });
  if (job.data?.response)
    return <GroundedAnswer response={job.data.response} />;
  const pending =
    job.isPending || (job.data?.status === "running" && attempts.current < 30);
  return (
    <p className="fine-print" role="status">
      {pending
        ? "کفش‌ها آماده‌اند؛ توضیح مستند در حال آماده شدن است…"
        : "توضیح تکمیلی در دسترس نیست؛ مشخصات و نتیجه‌های جست‌وجو را می‌توانی بررسی کنی."}
    </p>
  );
}
