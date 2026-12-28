import { ApiStatus } from "@/components/api-status";

const PIPELINE = [
  { step: "Objective", detail: "Describe the goal in plain English" },
  { step: "Data", detail: "Profile, clean and validate the dataset" },
  { step: "Features", detail: "Engineer and select features" },
  { step: "Training", detail: "Train and tune candidate models" },
  { step: "Evaluation", detail: "Compare, explain and check for leakage" },
  { step: "Approval", detail: "A human approves the model" },
  { step: "Deployment", detail: "Serve it as a REST API" },
  { step: "Monitoring", detail: "Watch for drift, retrain behind a gate" },
];

export default function OverviewPage() {
  return (
    <div className="space-y-10">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-white">Overview</h1>
        <p className="mt-1 max-w-2xl text-zinc-400">
          Upload a dataset, describe what you want to predict, and a team of agents takes it from
          raw data to a deployed, monitored model.
        </p>
      </header>

      <section aria-labelledby="status-heading" className="space-y-3">
        <h2 id="status-heading" className="text-sm font-medium text-zinc-300">
          Backend
        </h2>
        <ApiStatus />
      </section>

      <section aria-labelledby="pipeline-heading" className="space-y-3">
        <h2 id="pipeline-heading" className="text-sm font-medium text-zinc-300">
          Pipeline
        </h2>
        <ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {PIPELINE.map((item, index) => (
            <li key={item.step} className="rounded-lg border border-zinc-800 bg-zinc-900 p-4">
              <p className="text-xs text-zinc-500">Step {index + 1}</p>
              <p className="mt-1 font-medium text-white">{item.step}</p>
              <p className="mt-1 text-sm text-zinc-400">{item.detail}</p>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}
