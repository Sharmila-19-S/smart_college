import "./globals.css";
import Sidebar from "@/components/Sidebar";

export const metadata = {
  title: "Smart College Dashboard",
  description: "AI-powered classroom automation dashboard",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <div className="bg-ornament" />
        <div className="mx-auto grid min-h-screen max-w-[1500px] grid-cols-1 gap-4 p-4 lg:grid-cols-[260px_1fr]">
          <Sidebar />
          <main>{children}</main>
        </div>
      </body>
    </html>
  );
}
