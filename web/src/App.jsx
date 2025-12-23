import React, { useState, useEffect } from 'react'
import './App.css'

const API_BASE_URL = 'https://s-itmo.ru'

function App() {
  const [activeSection, setActiveSection] = useState('shortener')
  const [originalUrl, setOriginalUrl] = useState('')
  const [shortUrl, setShortUrl] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [analytics, setAnalytics] = useState([])
  const [analyticsLoading, setAnalyticsLoading] = useState(false)

  const validateUrl = (url) => {
    try {
      if (!url.startsWith('http://') && !url.startsWith('https://')) {
        url = 'https://' + url
      }
      new URL(url)
      return url
    } catch {
      return null
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setShortUrl('')

    if (!originalUrl.trim()) {
      setError('Пожалуйста, введите ссылку')
      return
    }

    const validatedUrl = validateUrl(originalUrl.trim())
    if (!validatedUrl) {
      setError('Пожалуйста, введите корректную ссылку')
      return
    }

    setLoading(true)

    try {
      const response = await fetch(`${API_BASE_URL}/api/links`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ original_url: validatedUrl }),
      })

      if (!response.ok) {
        throw new Error('Ошибка при создании ссылки')
      }

      const data = await response.json()
      // Используем short_url из ответа бэкенда
      setShortUrl(data.short_url || `${API_BASE_URL}/${data.short_code}`)
      setOriginalUrl('')
      
      // Обновляем аналитику после создания ссылки
      if (activeSection === 'analytics') {
        fetchAnalytics()
      }
    } catch (err) {
      if (err.name === 'TypeError' && err.message.includes('fetch')) {
        setError('Не удалось подключиться к серверу. Убедитесь, что бэкенд запущен.')
      } else {
        setError(err.message || 'Произошла ошибка. Попробуйте позже.')
      }
    } finally {
      setLoading(false)
    }
  }

  const fetchAnalytics = async () => {
    setAnalyticsLoading(true)
    try {
      const response = await fetch(`${API_BASE_URL}/api/links`)
      if (response.ok) {
        const data = await response.json()
        setAnalytics(data)
      } else {
        console.error('Ошибка загрузки аналитики:', response.statusText)
      }
    } catch (err) {
      console.error('Ошибка загрузки аналитики:', err)
      if (err.name === 'TypeError' && err.message.includes('fetch')) {
        setError('Не удалось подключиться к серверу. Убедитесь, что бэкенд запущен.')
      }
    } finally {
      setAnalyticsLoading(false)
    }
  }

  useEffect(() => {
    if (activeSection === 'analytics') {
      fetchAnalytics()
    }
  }, [activeSection])

  const handleCopy = () => {
    if (shortUrl) {
      navigator.clipboard.writeText(shortUrl)
      alert('Ссылка скопирована в буфер обмена!')
    }
  }

  const formatDate = (dateString) => {
    const date = new Date(dateString)
    return date.toLocaleString('ru-RU', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-container">
          <div className="logo-section">
            <img 
              src="https://upload.wikimedia.org/wikipedia/commons/thumb/1/19/ITMO_University_logo.png/500px-ITMO_University_logo.png" 
              alt="ИТМО" 
              className="logo"
            />
            <h1 className="app-title">Сокращение ссылок</h1>
          </div>
          <nav className="nav">
            <button
              className="nav-button nav-toggle"
              onClick={() => {
                setActiveSection(activeSection === 'shortener' ? 'analytics' : 'shortener')
                setError('')
              }}
            >
              {activeSection === 'shortener' ? 'Аналитика' : 'Создать'}
            </button>
          </nav>
        </div>
      </header>

      <main className="main-content">
        {activeSection === 'shortener' && (
          <div className="shortener-section">
            <div className="section-container">
              <h2 className="section-title">Новая ссылка</h2>
              <p className="section-subtitle">Введите URL для сокращения</p>
              
              <form className="form" onSubmit={handleSubmit}>
                <div className="input-group">
                  <input
                    type="text"
                    className="input"
                    placeholder="https://example.com/very/long/url"
                    value={originalUrl}
                    onChange={(e) => setOriginalUrl(e.target.value)}
                    disabled={loading}
                  />
                  <button 
                    type="submit" 
                    className="button button-primary"
                    disabled={loading}
                  >
                    {loading ? 'Создание...' : 'Создать'}
                  </button>
                </div>
                {error && <div className="error">{error}</div>}
              </form>

              {shortUrl && (
                <div className="result">
                  <div className="result-label">Ваша короткая ссылка:</div>
                  <div className="result-content">
                    <input
                      type="text"
                      className="result-input"
                      value={shortUrl}
                      readOnly
                    />
                    <button 
                      className="button button-secondary"
                      onClick={handleCopy}
                    >
                      Копировать
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {activeSection === 'analytics' && (
          <div className="analytics-section">
            <div className="section-container">
              <h2 className="section-title">Аналитика ссылок</h2>
              <p className="section-subtitle">Все созданные ссылки и их статистика</p>
              
              {error && activeSection === 'analytics' && (
                <div className="error" style={{ marginBottom: '20px' }}>{error}</div>
              )}
              {analyticsLoading ? (
                <div className="loading">Загрузка...</div>
              ) : analytics.length === 0 ? (
                <div className="empty-state">Пока нет созданных ссылок</div>
              ) : (
                <div className="analytics-table-container">
                  <table className="analytics-table">
                    <thead>
                      <tr>
                        <th>Оригинальная ссылка</th>
                        <th>Короткая ссылка</th>
                        <th>Переходов</th>
                        <th>Дата создания</th>
                      </tr>
                    </thead>
                    <tbody>
                      {analytics.map((link) => (
                        <tr key={link.id}>
                          <td className="url-cell">
                            <a 
                              href={link.original_url} 
                              target="_blank" 
                              rel="noopener noreferrer"
                              className="url-link"
                            >
                              {link.original_url.length > 50 
                                ? link.original_url.substring(0, 50) + '...' 
                                : link.original_url}
                            </a>
                          </td>
                          <td className="url-cell">
                            <a 
                              href={link.short_url || `${API_BASE_URL}/${link.short_code}`}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="url-link short-url"
                            >
                              {link.short_url 
                                ? (() => {
                                    try {
                                      const url = new URL(link.short_url)
                                      return url.hostname + url.pathname
                                    } catch {
                                      return link.short_url
                                    }
                                  })()
                                : `${new URL(API_BASE_URL).hostname}/${link.short_code}`}
                            </a>
                          </td>
                          <td className="clicks-cell">{link.clicks || 0}</td>
                          <td className="date-cell">{formatDate(link.created_at)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

export default App
