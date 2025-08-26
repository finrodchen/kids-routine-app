import React, { useState, useEffect } from 'react';
import './App.css';
import axios from 'axios';
import { Button } from './components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Badge } from './components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { Trash2, Plus, Star, Users, BookOpen, Calendar, CheckCircle } from 'lucide-react';
import { Toaster } from './components/ui/sonner';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [user, setUser] = useState(null);
  const [children, setChildren] = useState([]);
  const [selectedChild, setSelectedChild] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [currentView, setCurrentView] = useState('login'); // login, dashboard, children, tasks
  const [loading, setLoading] = useState(false);

  // Auth forms
  const [loginForm, setLoginForm] = useState({ email: '', password: '' });
  const [registerForm, setRegisterForm] = useState({ name: '', email: '', password: '' });
  const [isRegisterMode, setIsRegisterMode] = useState(false);

  // Child form
  const [childForm, setChildForm] = useState({ name: '', age: '' });

  // Task form
  const [taskForm, setTaskForm] = useState({ title: '', points: '', taskType: 'once' });

  useEffect(() => {
    const token = localStorage.getItem('token');
    const userData = localStorage.getItem('user');
    if (token && userData) {
      setUser(JSON.parse(userData));
      setCurrentView('dashboard');
      fetchChildren();
    }
  }, []);

  const fetchChildren = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/children`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setChildren(response.data);
    } catch (error) {
      console.error('Error fetching children:', error);
      toast.error('載入孩子資料失敗');
    }
  };

  const fetchTasks = async (childId) => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/children/${childId}/tasks`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setTasks(response.data);
    } catch (error) {
      console.error('Error fetching tasks:', error);
      toast.error('載入任務失敗');
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const response = await axios.post(`${API}/parents/login`, loginForm);
      const { access_token, parent } = response.data;
      
      localStorage.setItem('token', access_token);
      localStorage.setItem('user', JSON.stringify(parent));
      setUser(parent);
      setCurrentView('dashboard');
      fetchChildren();
      toast.success('登入成功！');
    } catch (error) {
      toast.error(error.response?.data?.detail || '登入失敗');
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const response = await axios.post(`${API}/parents/register`, registerForm);
      const { access_token, parent } = response.data;
      
      localStorage.setItem('token', access_token);
      localStorage.setItem('user', JSON.stringify(parent));
      setUser(parent);
      setCurrentView('dashboard');
      fetchChildren();
      toast.success('註冊成功！');
    } catch (error) {
      toast.error(error.response?.data?.detail || '註冊失敗');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setUser(null);
    setChildren([]);
    setSelectedChild(null);
    setTasks([]);
    setCurrentView('login');
    toast.success('已登出');
  };

  const handleCreateChild = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const token = localStorage.getItem('token');
      await axios.post(`${API}/children`, {
        name: childForm.name,
        age: parseInt(childForm.age)
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      setChildForm({ name: '', age: '' });
      fetchChildren();
      toast.success('新增孩子成功！');
    } catch (error) {
      toast.error(error.response?.data?.detail || '新增孩子失敗');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteChild = async (childId) => {
    if (!window.confirm('確定要刪除這位孩子嗎？')) return;
    
    try {
      const token = localStorage.getItem('token');
      await axios.delete(`${API}/children/${childId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      fetchChildren();
      if (selectedChild?.id === childId) {
        setSelectedChild(null);
        setTasks([]);
        setCurrentView('dashboard');
      }
      toast.success('刪除成功');
    } catch (error) {
      toast.error(error.response?.data?.detail || '刪除失敗');
    }
  };

  const handleCreateTask = async (e) => {
    e.preventDefault();
    if (!selectedChild) return;
    
    setLoading(true);
    try {
      const token = localStorage.getItem('token');
      await axios.post(`${API}/children/${selectedChild.id}/tasks`, {
        title: taskForm.title,
        points: parseInt(taskForm.points),
        task_type: taskForm.taskType
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      setTaskForm({ title: '', points: '', taskType: 'once' });
      fetchTasks(selectedChild.id);
      fetchChildren(); // Refresh to get updated points
      toast.success('新增任務成功！');
    } catch (error) {
      toast.error(error.response?.data?.detail || '新增任務失敗');
    } finally {
      setLoading(false);
    }
  };

  const handleToggleTask = async (taskId, task) => {
    try {
      const token = localStorage.getItem('token');
      
      // For daily tasks, always try to complete (never uncomplete)
      const shouldComplete = task.task_type === 'daily' ? true : !task.is_completed;
      
      const response = await axios.put(`${API}/tasks/${taskId}`, {
        is_completed: shouldComplete
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      fetchTasks(selectedChild.id);
      fetchChildren(); // Refresh to get updated points
      
      if (response.data.message) {
        if (response.data.message.includes('+')) {
          toast.success(response.data.message);
        } else {
          toast.info(response.data.message);
        }
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || '更新任務失敗');
    }
  };

  const isTaskCompletedToday = (task) => {
    if (task.task_type !== 'daily') return task.is_completed;
    
    const today = new Date().toISOString().split('T')[0];
    return task.last_completed_date === today;
  };

  const handleDeleteTask = async (taskId) => {
    if (!window.confirm('確定要刪除此任務嗎？')) return;
    
    try {
      const token = localStorage.getItem('token');
      await axios.delete(`${API}/tasks/${taskId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      fetchTasks(selectedChild.id);
      fetchChildren(); // Refresh to get updated points
      toast.success('任務已刪除');
    } catch (error) {
      toast.error(error.response?.data?.detail || '刪除任務失敗');
    }
  };

  const selectChild = (child) => {
    setSelectedChild(child);
    setCurrentView('tasks');
    fetchTasks(child.id);
  };

  if (currentView === 'login') {
    return (
      <div className="app-container">
        <div className="login-container">
          <Card className="login-card">
            <CardHeader className="text-center">
              <CardTitle className="login-title">
                {isRegisterMode ? '註冊新帳號' : '家長登入'}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={isRegisterMode ? handleRegister : handleLogin}>
                {isRegisterMode && (
                  <div className="form-group">
                    <Label htmlFor="name">姓名</Label>
                    <Input
                      id="name"
                      type="text"
                      value={registerForm.name}
                      onChange={(e) => setRegisterForm({...registerForm, name: e.target.value})}
                      required
                    />
                  </div>
                )}
                <div className="form-group">
                  <Label htmlFor="email">電子郵件</Label>
                  <Input
                    id="email"
                    type="email"
                    value={isRegisterMode ? registerForm.email : loginForm.email}
                    onChange={(e) => {
                      if (isRegisterMode) {
                        setRegisterForm({...registerForm, email: e.target.value});
                      } else {
                        setLoginForm({...loginForm, email: e.target.value});
                      }
                    }}
                    required
                  />
                </div>
                <div className="form-group">
                  <Label htmlFor="password">密碼</Label>
                  <Input
                    id="password"
                    type="password"
                    value={isRegisterMode ? registerForm.password : loginForm.password}
                    onChange={(e) => {
                      if (isRegisterMode) {
                        setRegisterForm({...registerForm, password: e.target.value});
                      } else {
                        setLoginForm({...loginForm, password: e.target.value});
                      }
                    }}
                    required
                  />
                </div>
                <Button type="submit" className="login-btn" disabled={loading}>
                  {loading ? '處理中...' : isRegisterMode ? '註冊' : '登入'}
                </Button>
              </form>
              <div className="auth-switch">
                <Button
                  variant="ghost"
                  onClick={() => setIsRegisterMode(!isRegisterMode)}
                >
                  {isRegisterMode ? '已有帳號？點此登入' : '沒有帳號？點此註冊'}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
        <Toaster />
      </div>
    );
  }

  if (currentView === 'dashboard') {
    return (
      <div className="app-container">
        <header className="app-header">
          <h1 className="app-title">小寶貝作息管理</h1>
          <div className="header-actions">
            <span className="welcome-text">歡迎，{user?.name}</span>
            <Button variant="outline" onClick={handleLogout}>登出</Button>
          </div>
        </header>

        <main className="main-content">
          <div className="dashboard-grid">
            <Card className="dashboard-card" onClick={() => setCurrentView('children')}>
              <CardContent className="card-content">
                <Users className="card-icon" />
                <h3 className="card-title">我的孩子</h3>
                <p className="card-desc">管理孩子檔案</p>
                <Badge variant="secondary">{children.length} 位孩子</Badge>
              </CardContent>
            </Card>

            {children.map(child => (
              <Card key={child.id} className="child-card" onClick={() => selectChild(child)}>
                <CardContent className="card-content">
                  <BookOpen className="card-icon child-icon" />
                  <h3 className="card-title">{child.name}</h3>
                  <p className="card-desc">{child.age} 歲</p>
                  <div className="points-display">
                    <Star className="points-icon" />
                    <span className="points-text">{child.points} 分</span>
                  </div>
                </CardContent>
              </Card>
            ))}

            <Card className="add-child-card" onClick={() => setCurrentView('children')}>
              <CardContent className="card-content">
                <Plus className="card-icon add-icon" />
                <h3 className="card-title">新增孩子</h3>
                <p className="card-desc">建立新的孩子檔案</p>
              </CardContent>
            </Card>
          </div>
        </main>
        <Toaster />
      </div>
    );
  }

  if (currentView === 'children') {
    return (
      <div className="app-container">
        <header className="app-header">
          <Button variant="outline" onClick={() => setCurrentView('dashboard')}>← 返回</Button>
          <h1 className="app-title">孩子管理</h1>
          <Button variant="outline" onClick={handleLogout}>登出</Button>
        </header>

        <main className="main-content">
          <Card className="form-card">
            <CardHeader>
              <CardTitle>新增孩子</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreateChild} className="child-form">
                <div className="form-row">
                  <div className="form-group">
                    <Label htmlFor="childName">姓名</Label>
                    <Input
                      id="childName"
                      type="text"
                      value={childForm.name}
                      onChange={(e) => setChildForm({...childForm, name: e.target.value})}
                      required
                    />
                  </div>
                  <div className="form-group">
                    <Label htmlFor="childAge">年齡</Label>
                    <Input
                      id="childAge"
                      type="number"
                      value={childForm.age}
                      onChange={(e) => setChildForm({...childForm, age: e.target.value})}
                      required
                      min="1"
                      max="18"
                    />
                  </div>
                </div>
                <Button type="submit" disabled={loading}>
                  {loading ? '新增中...' : '新增孩子'}
                </Button>
              </form>
            </CardContent>
          </Card>

          <div className="children-list">
            {children.map(child => (
              <Card key={child.id} className="child-item">
                <CardContent className="child-item-content">
                  <div className="child-info">
                    <h3 className="child-name">{child.name}</h3>
                    <p className="child-age">{child.age} 歲</p>
                    <div className="child-points">
                      <Star className="points-icon" />
                      <span>{child.points} 分</span>
                    </div>
                  </div>
                  <div className="child-actions">
                    <Button onClick={() => selectChild(child)}>管理任務</Button>
                    <Button
                      variant="destructive"
                      size="icon"
                      onClick={() => handleDeleteChild(child.id)}
                    >
                      <Trash2 className="icon" />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </main>
        <Toaster />
      </div>
    );
  }

  if (currentView === 'tasks' && selectedChild) {
    return (
      <div className="app-container">
        <header className="app-header">
          <Button variant="outline" onClick={() => setCurrentView('dashboard')}>← 返回</Button>
          <h1 className="app-title">{selectedChild.name} 的任務</h1>
          <div className="child-points-header">
            <Star className="points-icon" />
            <span>{children.find(c => c.id === selectedChild.id)?.points || 0} 分</span>
          </div>
        </header>

        <main className="main-content">
          <Card className="form-card">
            <CardHeader>
              <CardTitle>新增任務</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreateTask} className="task-form">
                <div className="form-row">
                  <div className="form-group flex-grow">
                    <Label htmlFor="taskTitle">任務標題</Label>
                    <Input
                      id="taskTitle"
                      type="text"
                      placeholder="例如：刷牙、寫作業"
                      value={taskForm.title}
                      onChange={(e) => setTaskForm({...taskForm, title: e.target.value})}
                      required
                    />
                  </div>
                  <div className="form-group">
                    <Label htmlFor="taskPoints">獲得點數</Label>
                    <Input
                      id="taskPoints"
                      type="number"
                      value={taskForm.points}
                      onChange={(e) => setTaskForm({...taskForm, points: e.target.value})}
                      required
                      min="1"
                      max="100"
                    />
                  </div>
                  <div className="form-group">
                    <Label htmlFor="taskType">任務類型</Label>
                    <Select value={taskForm.taskType} onValueChange={(value) => setTaskForm({...taskForm, taskType: value})}>
                      <SelectTrigger>
                        <SelectValue placeholder="選擇任務類型" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="once">一次性任務</SelectItem>
                        <SelectItem value="daily">每日重複</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <Button type="submit" disabled={loading}>
                  {loading ? '新增中...' : '新增任務'}
                </Button>
              </form>
            </CardContent>
          </Card>

          <div className="tasks-list">
            {tasks.map(task => {
              const isCompleted = isTaskCompletedToday(task);
              const isDaily = task.task_type === 'daily';
              
              return (
                <Card key={task.id} className={`task-item ${isCompleted ? 'completed' : ''} ${isDaily ? 'daily-task' : ''}`}>
                  <CardContent className="task-item-content">
                    <div className="task-info">
                      <div className="task-header">
                        <h3 className={`task-title ${isCompleted ? 'completed-text' : ''}`}>
                          {task.title}
                        </h3>
                        <div className="task-badges">
                          {isDaily && (
                            <Badge variant="outline" className="daily-badge">
                              <Calendar className="badge-icon" />
                              每日
                            </Badge>
                          )}
                          <div className="task-points">
                            <Star className="points-icon" />
                            <span>{task.points} 分</span>
                          </div>
                        </div>
                      </div>
                      {isDaily && isCompleted && (
                        <div className="completion-status">
                          <CheckCircle className="check-icon" />
                          <span>今日已完成</span>
                        </div>
                      )}
                    </div>
                    <div className="task-actions">
                      <Button
                        onClick={() => handleToggleTask(task.id, task)}
                        variant={isCompleted ? 'secondary' : 'default'}
                        className={isCompleted ? 'completed-btn' : 'complete-btn'}
                        disabled={isDaily && isCompleted}
                      >
                        {isDaily ? (isCompleted ? '今日已完成' : '完成今日') : (isCompleted ? '已完成' : '完成')}
                      </Button>
                      <Button
                        variant="destructive"
                        size="icon"
                        onClick={() => handleDeleteTask(task.id)}
                      >
                        <Trash2 className="icon" />
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
            
            {tasks.length === 0 && (
              <Card className="empty-state">
                <CardContent className="empty-content">
                  <BookOpen className="empty-icon" />
                  <h3>還沒有任務</h3>
                  <p>為 {selectedChild.name} 新增第一個任務吧！</p>
                </CardContent>
              </Card>
            )}
          </div>
        </main>
        <Toaster />
      </div>
    );
  }

  return null;
}

export default App;