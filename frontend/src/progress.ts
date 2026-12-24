import type { ReportSummary } from "./api";

export type StepState = "done" | "current" | "todo";
export type Step = { label: string; state: StepState };

export function flatProgress(reports: ReportSummary[]): { steps: Step[]; next: string } {
  const moveIn = reports.find((r) => r.kind === "move_in");
  const moveOut = reports.find((r) => r.kind === "move_out");
  const moveInSigned = moveIn?.status === "signed";
  const moveOutSigned = moveOut?.status === "signed";

  const steps: Step[] = [
    { label: "Move-in", state: moveInSigned ? "done" : "current" },
    { label: "Move-out", state: moveOutSigned ? "done" : moveInSigned ? "current" : "todo" },
    { label: "Settlement", state: moveOutSigned ? "current" : "todo" },
  ];

  let next = "Start the move-in report on the day you get the keys";
  if (moveIn?.status === "draft") next = "Finish and sign the move-in report";
  if (moveIn?.status === "awaiting_landlord") next = "Waiting for your landlord to sign the move-in report";
  if (moveInSigned) next = "Living here. Start the move-out report when you leave";
  if (moveOut?.status === "draft") next = "Finish and sign the move-out report";
  if (moveOut?.status === "awaiting_landlord") next = "Waiting for your landlord to sign the move-out report";
  if (moveOutSigned) next = "Check the deductions and your refund";

  return { steps, next };
}