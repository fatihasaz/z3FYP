import Sidebar  from './Sidebar'
import StatusBar from './StatusBar'

export default function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex h-screen flex-col overflow-hidden">
      <div className="flex flex-1 overflow-hidden">
        <Sidebar />
        <main className="flex-1 overflow-y-auto bg-bg-primary">
          {children}
        </main>
      </div>
      <StatusBar />
    </div>
  )
}
