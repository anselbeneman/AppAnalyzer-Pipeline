"use client";

import { ApplicationForm } from "./ApplicationForm";
import { MetricsPanel } from "./MetricsPanel";
import { ResultPanel } from "./ResultPanel";
import { StatusBadge } from "./StatusBadge";
import { gridStyle, pageStyle, panelGridStyle, shellStyle } from "./styles";
import { useAnalyzer } from "./useAnalyzer";

export function AnalyzerPage() {
  const analyzer = useAnalyzer();

  return (
    <main style={pageStyle}>
      <section style={shellStyle}>
        <header style={{ display: "flex", justifyContent: "space-between", gap: 16, flexWrap: "wrap" }}>
          <div>
            <p style={{ margin: 0, color: "#0f766e", fontSize: 13, fontWeight: 800 }}>Node + FastAPI Worker System</p>
            <h1 style={{ margin: "6px 0 0", fontSize: 32, lineHeight: 1.1 }}>Application Analyzer</h1>
          </div>
          <StatusBadge status={analyzer.currentStatus} />
        </header>

        <div style={gridStyle}>
          <ApplicationForm form={analyzer.form} loading={analyzer.loading} onFieldChange={analyzer.updateField} onSubmit={analyzer.submit} />
          <section style={panelGridStyle}>
            <ResultPanel
              analysis={analyzer.analysis}
              error={analyzer.error}
              loading={analyzer.loading}
              task={analyzer.task}
              onRefresh={() => analyzer.refreshTask()}
              onRetry={analyzer.retry}
            />
          </section>
        </div>

        <section style={panelGridStyle}>
          <MetricsPanel loading={analyzer.loading} metrics={analyzer.metrics} onRefresh={analyzer.refreshMetrics} />
        </section>
      </section>
    </main>
  );
}
