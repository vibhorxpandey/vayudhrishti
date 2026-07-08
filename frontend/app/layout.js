import './globals.css';
import ClientProviders from './ClientProviders';

export const metadata = {
  title: 'VayuDrishti Command Center',
  description: 'Hyperlocal Pollution Hotspot Engine',
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="theme-dark">
        <ClientProviders>{children}</ClientProviders>
      </body>
    </html>
  );
}
