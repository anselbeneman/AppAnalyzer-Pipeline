import type { ReactNode } from "react";

export const metadata = {
  title: "Node + FastAPI Worker System",
  description: "Node gateway, FastAPI backend and Celery worker pipeline for job application analysis."
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
