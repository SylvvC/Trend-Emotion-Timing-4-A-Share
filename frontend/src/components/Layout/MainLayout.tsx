import React from 'react';

interface MainLayoutProps {
  children: React.ReactNode;
}

export function MainLayout({ children }: MainLayoutProps) {
  return (
    <div className="min-h-screen bg-gradient-tet">
      <div className="container mx-auto max-w-7xl px-4 py-6">
        <header className="text-center mb-8">
          <h1 className="text-4xl lg:text-5xl font-bold text-gray-800 mb-4 text-shadow">
            🚀 TET综合分析仪表板 📊
          </h1>
        </header>

        <main className="space-y-8">
          {children}
        </main>
      </div>
    </div>
  );
}