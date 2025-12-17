module.exports = {
  apps: [{
    name: 'llm-ui-frontend',
    script: './venv/bin/python',
    args: 'llm_graphs.py',
    env: {
      NODE_ENV: 'production'
    }
  }]
};