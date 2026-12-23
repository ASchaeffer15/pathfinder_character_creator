import React from 'react';

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, errorMessage: '' };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      errorMessage: error?.message || 'An unexpected rendering error occurred.'
    };
  }

  componentDidCatch(error, info) {
    console.error('Application ErrorBoundary caught error:', error, info);
  }

  handleReset = () => {
    this.setState({ hasError: false, errorMessage: '' });
    if (this.props.onReset) {
      this.props.onReset();
    }
  };

  render() {
    if (this.state.hasError) {
      return (
        <div style={{
          minHeight: '100vh',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          background: '#0d1117',
          color: '#f8fafc',
          padding: '2rem',
          fontFamily: 'system-ui, sans-serif'
        }}>
          <div style={{
            maxWidth: '520px',
            background: '#161b26',
            border: '1px solid rgba(239, 68, 68, 0.45)',
            borderRadius: '12px',
            padding: '1.75rem',
            textAlign: 'center'
          }}>
            <h2 style={{ color: '#f87171', marginTop: 0 }}>Something went wrong</h2>
            <p style={{ color: '#cbd5e1', fontSize: '0.9rem', lineHeight: 1.5 }}>
              {this.state.errorMessage}
            </p>
            <button
              onClick={this.handleReset}
              style={{
                marginTop: '1rem',
                padding: '0.6rem 1.25rem',
                borderRadius: '6px',
                border: '1px solid #f59e0b',
                background: 'linear-gradient(135deg, #d97706 0%, #b45309 100%)',
                color: '#ffffff',
                fontWeight: 700,
                cursor: 'pointer'
              }}
            >
              Reset Character &amp; Recover
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
