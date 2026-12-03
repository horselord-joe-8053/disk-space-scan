export const metadata = {
  title: "Disk increase",
  description: "Largest byte gains and largest absolute sizes on this Mac.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, fontFamily: "ui-sans-serif, system-ui, sans-serif", background: "#0e1116", color: "#e7ecf3" }}>
        {children}
      </body>
    </html>
  );
}
