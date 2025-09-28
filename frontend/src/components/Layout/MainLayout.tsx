import React from 'react';
import { NavBar } from '../Navigation/NavBar';
import { Breadcrumb } from '../Navigation/Breadcrumb';

interface MainLayoutProps {
  children: React.ReactNode;
}

export function MainLayout({ children }: MainLayoutProps) {
  return (
    <div className="min-h-screen bg-gradient-tet">
      {/* 导航条 */}
      <NavBar />

      {/* 主体内容 */}
      <div className="container mx-auto max-w-7xl px-4 py-6">
        {/* 面包屑导航 */}
        <Breadcrumb />

        {/* 页面内容 */}
        <main className="space-y-8">
          {children}
        </main>
      </div>
    </div>
  );
}