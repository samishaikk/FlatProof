import type { Step } from "../progress";

export default function ProgressSteps({ steps }: { steps: Step[] }) {
  return (
    <ol className="progress">
      {steps.map((step) => (
        <li key={step.label} className={step.state}>
          {step.state === "done" ? "✓ " : ""}
          {step.label}
        </li>
      ))}
    </ol>
  );
}