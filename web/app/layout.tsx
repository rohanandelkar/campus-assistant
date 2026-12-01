import type { Metadata } from "next";
import "./style.css";

export const metadata: Metadata = {
  title: "Campus Assistant",
  description: "Answers grounded in official college documents.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
