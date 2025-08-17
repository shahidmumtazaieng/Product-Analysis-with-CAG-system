/**
 * Enhanced API Configuration Component
 * Frontend React component for managing user API keys with dynamic LLM selection
 */

import React, { useState, useEffect } from 'react';
import { 
  Card, 
  CardContent, 
  CardHeader, 
  TextField, 
  Button, 
  Select, 
  MenuItem, 
  FormControl, 
  InputLabel, 
  Alert, 
  Typography, 
  Box, 
  Grid, 
  Chip,
  CircularProgress,
  InputAdornment,
  IconButton,
  Tooltip,
  Accordion,
  AccordionSummary,
  AccordionDetails
} from '@mui/material';
import { 
  Visibility, 
  VisibilityOff, 
  Info, 
  CheckCircle, 
  Error, 
  ExpandMore,
  Security,
  Speed,
  Psychology,
  CloudSync
} from '@mui/icons-material';
import axios from 'axios';

const APIConfigurationComponent = () => {
  // State management
  const [formData, setFormData] = useState({
    llm_provider: 'anthropic',
    llm_api_key: '',
    bright_data_api_key: '',
    nickname: ''
  });
  
  const [providers, setProviders] = useState({});
  const [loading, setLoading] = useState(false);
  const [validating, setValidating] = useState(false);
  const [showKeys, setShowKeys] = useState({
    llm: false,
    brightData: false
  });
  
  const [validationStatus, setValidationStatus] = useState({
    llm: null,
    brightData: null
  });
  
  const [configStatus, setConfigStatus] = useState({
    is_configured: false,
    llm_provider: null,
    masked_llm_key: null,
    masked_bright_data_key: null
  });
  
  const [alerts, setAlerts] = useState([]);

  // Load providers and current configuration on mount
  useEffect(() => {
    loadProviders();
    loadCurrentConfiguration();
  }, []);

  const loadProviders = async () => {
    try {
      const response = await axios.get('/api/config/providers');
      if (response.data.success) {
        setProviders(response.data.providers);
        setFormData(prev => ({
          ...prev,
          llm_provider: response.data.default_provider
        }));
      }
    } catch (error) {
      console.error('Failed to load providers:', error);
      addAlert('Failed to load LLM providers', 'error');
    }
  };

  const loadCurrentConfiguration = async () => {
    try {
      const response = await axios.get('/api/config/status');
      if (response.data.success) {
        setConfigStatus(response.data);
        if (response.data.is_configured) {
          setFormData(prev => ({
            ...prev,
            llm_provider: response.data.llm_provider || 'anthropic'
          }));
        }
      }
    } catch (error) {
      console.error('Failed to load configuration status:', error);
    }
  };

  const addAlert = (message, severity = 'info', duration = 5000) => {
    const id = Date.now();
    setAlerts(prev => [...prev, { id, message, severity }]);
    setTimeout(() => {
      setAlerts(prev => prev.filter(alert => alert.id !== id));
    }, duration);
  };

  const handleInputChange = (field, value) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }));
    
    // Reset validation status when user types
    if (field === 'llm_api_key') {
      setValidationStatus(prev => ({ ...prev, llm: null }));
    } else if (field === 'bright_data_api_key') {
      setValidationStatus(prev => ({ ...prev, brightData: null }));
    }
  };

  const validateApiKey = async (type) => {
    setValidating(true);
    
    try {
      if (type === 'llm' && formData.llm_api_key) {
        // Basic format validation
        const provider = providers[formData.llm_provider];
        if (provider) {
          const keyLength = formData.llm_api_key.length;
          const meetsMinLength = keyLength >= provider.min_length;
          const hasCorrectPrefix = !provider.key_format.includes('...') || 
            formData.llm_api_key.startsWith(provider.key_format.split('...')[0]);
          
          if (meetsMinLength && hasCorrectPrefix) {
            setValidationStatus(prev => ({ ...prev, llm: 'valid' }));
            addAlert(`${provider.name} API key format is valid`, 'success');
          } else {
            setValidationStatus(prev => ({ ...prev, llm: 'invalid' }));
            addAlert(`Invalid ${provider.name} API key format. Expected: ${provider.key_format}`, 'error');
          }
        }
      } else if (type === 'brightData' && formData.bright_data_api_key) {
        // Basic format validation for Bright Data
        if (formData.bright_data_api_key.length >= 20) {
          setValidationStatus(prev => ({ ...prev, brightData: 'valid' }));
          addAlert('Bright Data API key format is valid', 'success');
        } else {
          setValidationStatus(prev => ({ ...prev, brightData: 'invalid' }));
          addAlert('Bright Data API key must be at least 20 characters', 'error');
        }
      }
    } catch (error) {
      setValidationStatus(prev => ({ 
        ...prev, 
        [type === 'llm' ? 'llm' : 'brightData']: 'invalid' 
      }));
      addAlert('Validation failed', 'error');
    }
    
    setValidating(false);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.llm_api_key || !formData.bright_data_api_key) {
      addAlert('Please fill in all required fields', 'warning');
      return;
    }
    
    setLoading(true);
    
    try {
      const response = await axios.post('/api/config/save', formData);
      
      if (response.data.success) {
        addAlert('API configuration saved successfully!', 'success');
        loadCurrentConfiguration(); // Reload status
        
        // Clear form
        setFormData(prev => ({
          ...prev,
          llm_api_key: '',
          bright_data_api_key: '',
          nickname: ''
        }));
        
        setValidationStatus({ llm: null, brightData: null });
      } else {
        addAlert(response.data.message || 'Failed to save configuration', 'error');
      }
    } catch (error) {
      const message = error.response?.data?.detail?.message || 
                    error.response?.data?.message || 
                    'Failed to save configuration';
      addAlert(message, 'error');
    }
    
    setLoading(false);
  };

  const getProviderIcon = (provider) => {
    switch (provider) {
      case 'anthropic': return '🤖';
      case 'openai': return '✨';
      case 'gemini': return '💎';
      case 'cohere': return '🧠';
      case 'groq': return '⚡';
      default: return '🔮';
    }
  };

  const selectedProvider = providers[formData.llm_provider];

  return (
    <Box sx={{ maxWidth: 800, margin: '0 auto', padding: 3 }}>
      {/* Alerts */}
      {alerts.map(alert => (
        <Alert 
          key={alert.id} 
          severity={alert.severity} 
          sx={{ mb: 2 }}
          onClose={() => setAlerts(prev => prev.filter(a => a.id !== alert.id))}
        >
          {alert.message}
        </Alert>
      ))}

      {/* Current Configuration Status */}
      {configStatus.is_configured && (
        <Card sx={{ mb: 3, backgroundColor: '#f8f9fa' }}>
          <CardHeader
            title={
              <Box display="flex" alignItems="center" gap={1}>
                <CheckCircle color="success" />
                <Typography variant="h6">Current Configuration</Typography>
              </Box>
            }
          />
          <CardContent>
            <Grid container spacing={2}>
              <Grid item xs={12} md={6}>
                <Typography variant="body2" color="textSecondary">LLM Provider</Typography>
                <Chip 
                  label={`${getProviderIcon(configStatus.llm_provider)} ${configStatus.llm_provider?.toUpperCase()}`}
                  color="primary" 
                  variant="outlined"
                />
              </Grid>
              <Grid item xs={12} md={6}>
                <Typography variant="body2" color="textSecondary">API Keys</Typography>
                <Typography variant="body2">
                  LLM: {configStatus.masked_llm_key}<br/>
                  Bright Data: {configStatus.masked_bright_data_key}
                </Typography>
              </Grid>
            </Grid>
          </CardContent>
        </Card>
      )}

      {/* Main Configuration Form */}
      <Card>
        <CardHeader
          title={
            <Box display="flex" alignItems="center" gap={1}>
              <Security color="primary" />
              <Typography variant="h5">API Configuration</Typography>
            </Box>
          }
          subheader="Configure your LLM and Bright Data API keys for personalized analytics"
        />
        <CardContent>
          <form onSubmit={handleSubmit}>
            <Grid container spacing={3}>
              
              {/* LLM Provider Selection */}
              <Grid item xs={12}>
                <FormControl fullWidth>
                  <InputLabel>LLM Provider</InputLabel>
                  <Select
                    value={formData.llm_provider}
                    onChange={(e) => handleInputChange('llm_provider', e.target.value)}
                    label="LLM Provider"
                  >
                    {Object.entries(providers).map(([key, provider]) => (
                      <MenuItem key={key} value={key}>
                        <Box display="flex" alignItems="center" gap={1} width="100%">
                          <span>{getProviderIcon(key)}</span>
                          <Box flex={1}>
                            <Typography variant="body1">{provider.name}</Typography>
                            <Typography variant="caption" color="textSecondary">
                              {provider.description}
                            </Typography>
                          </Box>
                          <Box display="flex" gap={0.5}>
                            {provider.features.map(feature => (
                              <Chip key={feature} label={feature} size="small" variant="outlined" />
                            ))}
                          </Box>
                        </Box>
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Grid>

              {/* LLM API Key */}
              <Grid item xs={12}>
                <TextField
                  fullWidth
                  label={`${selectedProvider?.name || 'LLM'} API Key`}
                  type={showKeys.llm ? 'text' : 'password'}
                  value={formData.llm_api_key}
                  onChange={(e) => handleInputChange('llm_api_key', e.target.value)}
                  placeholder={selectedProvider?.key_format || 'Enter your API key...'}
                  helperText={
                    <Box display="flex" alignItems="center" gap={1}>
                      <Typography variant="caption">
                        Format: {selectedProvider?.key_format} (min {selectedProvider?.min_length} chars)
                      </Typography>
                      {validationStatus.llm === 'valid' && <CheckCircle fontSize="small" color="success" />}
                      {validationStatus.llm === 'invalid' && <Error fontSize="small" color="error" />}
                    </Box>
                  }
                  InputProps={{
                    endAdornment: (
                      <InputAdornment position="end">
                        <IconButton
                          onClick={() => setShowKeys(prev => ({ ...prev, llm: !prev.llm }))}
                          edge="end"
                        >
                          {showKeys.llm ? <VisibilityOff /> : <Visibility />}
                        </IconButton>
                        <Tooltip title="Validate API key format">
                          <IconButton
                            onClick={() => validateApiKey('llm')}
                            disabled={!formData.llm_api_key || validating}
                          >
                            {validating ? <CircularProgress size={20} /> : <Info />}
                          </IconButton>
                        </Tooltip>
                      </InputAdornment>
                    )
                  }}
                  required
                />
              </Grid>

              {/* Bright Data API Key */}
              <Grid item xs={12}>
                <TextField
                  fullWidth
                  label="Bright Data API Key"
                  type={showKeys.brightData ? 'text' : 'password'}
                  value={formData.bright_data_api_key}
                  onChange={(e) => handleInputChange('bright_data_api_key', e.target.value)}
                  placeholder="Enter your Bright Data API key..."
                  helperText={
                    <Box display="flex" alignItems="center" gap={1}>
                      <Typography variant="caption">
                        Get your API key from Bright Data dashboard (min 20 chars)
                      </Typography>
                      {validationStatus.brightData === 'valid' && <CheckCircle fontSize="small" color="success" />}
                      {validationStatus.brightData === 'invalid' && <Error fontSize="small" color="error" />}
                    </Box>
                  }
                  InputProps={{
                    endAdornment: (
                      <InputAdornment position="end">
                        <IconButton
                          onClick={() => setShowKeys(prev => ({ ...prev, brightData: !prev.brightData }))}
                          edge="end"
                        >
                          {showKeys.brightData ? <VisibilityOff /> : <Visibility />}
                        </IconButton>
                        <Tooltip title="Validate API key format">
                          <IconButton
                            onClick={() => validateApiKey('brightData')}
                            disabled={!formData.bright_data_api_key || validating}
                          >
                            {validating ? <CircularProgress size={20} /> : <Info />}
                          </IconButton>
                        </Tooltip>
                      </InputAdornment>
                    )
                  }}
                  required
                />
              </Grid>

              {/* Optional Nickname */}
              <Grid item xs={12}>
                <TextField
                  fullWidth
                  label="Configuration Nickname (Optional)"
                  value={formData.nickname}
                  onChange={(e) => handleInputChange('nickname', e.target.value)}
                  placeholder="e.g., My Production Keys"
                  helperText="Give this configuration a memorable name"
                />
              </Grid>

              {/* Submit Button */}
              <Grid item xs={12}>
                <Button
                  type="submit"
                  variant="contained"
                  size="large"
                  disabled={loading || !formData.llm_api_key || !formData.bright_data_api_key}
                  startIcon={loading ? <CircularProgress size={20} /> : <Security />}
                  fullWidth
                  sx={{ mt: 2 }}
                >
                  {loading ? 'Saving Configuration...' : 'Save API Configuration'}
                </Button>
              </Grid>
            </Grid>
          </form>

          {/* Help Section */}
          <Accordion sx={{ mt: 3 }}>
            <AccordionSummary expandIcon={<ExpandMore />}>
              <Typography variant="h6">Need Help Getting API Keys?</Typography>
            </AccordionSummary>
            <AccordionDetails>
              <Grid container spacing={2}>
                <Grid item xs={12} md={6}>
                  <Typography variant="subtitle2" gutterBottom>
                    🤖 Get LLM API Keys:
                  </Typography>
                  <Typography variant="body2" component="div">
                    • <strong>Anthropic:</strong> Visit console.anthropic.com<br/>
                    • <strong>OpenAI:</strong> Visit platform.openai.com<br/>
                    • <strong>Google Gemini:</strong> Visit aistudio.google.com<br/>
                    • <strong>Cohere:</strong> Visit dashboard.cohere.ai<br/>
                    • <strong>Groq:</strong> Visit console.groq.com
                  </Typography>
                </Grid>
                <Grid item xs={12} md={6}>
                  <Typography variant="subtitle2" gutterBottom>
                    🌐 Get Bright Data API Key:
                  </Typography>
                  <Typography variant="body2">
                    1. Sign up at brightdata.com<br/>
                    2. Go to your dashboard<br/>
                    3. Navigate to API section<br/>
                    4. Generate a new API key
                  </Typography>
                </Grid>
              </Grid>
            </AccordionDetails>
          </Accordion>
          
          {/* Security Note */}
          <Alert severity="info" sx={{ mt: 2 }}>
            <Typography variant="body2">
              🔐 <strong>Security:</strong> Your API keys are encrypted and stored securely. 
              We never see your actual keys - only you can access your configured services.
            </Typography>
          </Alert>
        </CardContent>
      </Card>
    </Box>
  );
};

export default APIConfigurationComponent;
