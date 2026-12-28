import { Navigate, Route, Routes } from 'react-router-dom'
import Header from './components/Header'
import Footer from './components/Footer'
import Home from './pages/Home'
import Category from './pages/Category'
import Book from './pages/Book'
import Reader from './pages/Reader'
import { SearchProvider } from './search/SearchProvider'
import ErrorBoundary from './components/ErrorBoundary'
import './styles/app.css'

export default function App() {
  return (
    <SearchProvider>
      <ErrorBoundary>
      <Routes>
        {/* 阅读页是独立沉浸布局，不带全局 Header */}
        <Route path="/read/history/wen-xian-tong-kao/002/0001" element={<Navigate replace to="/read/history/wen-xian-tong-kao/002/0002" />} />
        <Route path="/read/*" element={<Reader />} />
        <Route
          path="*"
          element={
            <>
              <Header />
              <Routes>
                <Route path="/" element={<Home />} />
                <Route path="/category/:id" element={<Category />} />
                <Route path="/book/*" element={<Book />} />
              </Routes>
              <Footer />
            </>
          }
        />
      </Routes>
      </ErrorBoundary>
    </SearchProvider>
  )
}
