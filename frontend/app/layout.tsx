import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "PhDCompass — Find your research direction",
  description: "Discover academic supervisors and research opportunities with evidence you can verify."
};
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
