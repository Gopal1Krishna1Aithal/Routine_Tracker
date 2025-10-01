import streamlit as st
import json
import os
from datetime import datetime, timedelta
import calendar
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import random
import time
import hashlib
from typing import Dict, List, Optional, Tuple

# --- Enhanced Constants and Configuration ---
DATA_FILE = 'data.json'
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["January", "February", "March", "April", "May", "June", 
          "July", "August", "September", "October", "November", "December"]

MOTIVATIONAL_QUOTES = [
    "The secret of getting ahead is getting started.", "Well done is better than well said.",
    "You don't have to be great to start, but you have to start to be great.",
    "A year from now you may wish you had started today.", "The future depends on what you do today.",
    "Small daily improvements lead to stunning results.", "Consistency is the key to achievement.",
    "Productivity is never an accident. It's the result of commitment to excellence.",
    "Your future is created by what you do today, not tomorrow.",
    "The way to get started is to quit talking and begin doing.",
    "Don't let yesterday take up too much of today.", "You generate your own environment."
]

ACHIEVEMENTS = {
    "perfect_day": {"name": "Perfect Day! ✨", "desc": "Complete all tasks in a single day.", "icon": "✨", "points": 50},
    "streak_7": {"name": "7-Day Streak 🔥", "desc": "Complete at least one task for 7 consecutive days.", "icon": "🔥", "points": 30},
    "streak_30": {"name": "Monthly Master 📅", "desc": "Maintain a streak for 30 consecutive days.", "icon": "📅", "points": 100},
    "tasks_100": {"name": "Task Master 🎯", "desc": "Complete 100 total tasks.", "icon": "🎯", "points": 25},
    "tasks_500": {"name": "Productivity Guru 🧠", "desc": "Complete 500 total tasks.", "icon": "🧠", "points": 75},
    "early_bird": {"name": "Early Bird 🌅", "desc": "Complete your morning routine 5 days in a row.", "icon": "🌅", "points": 20},
    "night_owl": {"name": "Night Owl 🌙", "desc": "Complete your evening routine 5 days in a row.", "icon": "🌙", "points": 20},
    "week_warrior": {"name": "Week Warrior ⚔️", "desc": "Complete all tasks for an entire week.", "icon": "⚔️", "points": 40},
    "template_titan": {"name": "Template Titan 🏗️", "desc": "Create 5 different routine templates.", "icon": "🏗️", "points": 15},
    "analyst": {"name": "Data Analyst 📊", "desc": "View analytics for 10 different days.", "icon": "📊", "points": 10}
}

class RoutineTracker:
    def __init__(self):
        st.set_page_config(
            layout="wide",
            page_title="Routine Tracker Pro",
            page_icon="✅",
            initial_sidebar_state="expanded"
        )
        
        # Initialize all session state variables
        self._init_session_state()
        
        # Load data and apply styling
        if 'data' not in st.session_state:
            st.session_state.data = self._load_data()
        self.load_styling()

    def _init_session_state(self):
        """Initialize all session state variables"""
        defaults = {
            'selected_date': datetime.now().date(),
            'current_month': datetime.now().date(),
            'editing_task': None,
            'show_edit_modal': False,
            'editing_template_task': None,
            'delete_confirm': None,
            'show_welcome': True,
            'current_view': 'dashboard',
            'analytics_start_date': (datetime.now() - timedelta(days=30)).date(),
            'analytics_end_date': datetime.now().date(),
            'last_achievement_check': None
        }
        
        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value

    def _get_initial_data(self) -> Dict:
        """Return initial data structure with enhanced stats"""
        return {
            "templates": {
                "Morning Routine": [
                    {"task": "Exercise", "notes": "15 minutes of cardio", "subtasks": ["Warm-up", "Main set", "Cool-down"], "priority": "medium"},
                    {"task": "Meditate", "notes": "5 minutes of mindfulness", "subtasks": [], "priority": "high"},
                    {"task": "Healthy Breakfast", "notes": "Start your day right", "subtasks": [], "priority": "high"}
                ],
                "Evening Routine": [
                    {"task": "Journal", "notes": "One page entry", "subtasks": [], "priority": "medium"},
                    {"task": "Plan Tomorrow", "notes": "Review upcoming tasks", "subtasks": [], "priority": "high"},
                    {"task": "Digital Detox", "notes": "No screens 1 hour before bed", "subtasks": [], "priority": "medium"}
                ],
                "Work Routine": [
                    {"task": "Priority Tasks", "notes": "Top 3 tasks for the day", "subtasks": [], "priority": "high"},
                    {"task": "Email Management", "notes": "Process inbox", "subtasks": [], "priority": "medium"}
                ]
            },
            "daily_tasks": {},
            "achievements_unlocked": [],
            "settings": {
                "theme": "Light",
                "notifications": True,
                "auto_save": True,
                "default_view": "dashboard"
            },
            "stats": {
                "total_tasks_completed": 0,
                "current_streak": 0,
                "longest_streak": 0,
                "total_points": 0,
                "productivity_score": 0,
                "completion_rate": 0,
                "most_productive_day": None,
                "best_routine": None
            },
            "user_profile": {
                "name": "User",
                "join_date": datetime.now().strftime("%Y-%m-%d"),
                "level": 1,
                "experience": 0
            }
        }

    def _load_data(self) -> Dict:
        """Load data with enhanced error handling and backup system"""
        if not os.path.exists(DATA_FILE):
            return self._create_initial_data_file()
        
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return self._migrate_data(data)
        except (json.JSONDecodeError, FileNotFoundError, UnicodeDecodeError) as e:
            return self._handle_corrupted_data(e)

    def _create_initial_data_file(self) -> Dict:
        """Create initial data file and return data"""
        initial_data = self._get_initial_data()
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(initial_data, f, indent=4, ensure_ascii=False)
        return initial_data

    def _migrate_data(self, data: Dict) -> Dict:
        """Migrate old data format to new format"""
        # Ensure all required fields exist
        initial_data = self._get_initial_data()
        
        for key in initial_data:
            if key not in data:
                data[key] = initial_data[key]
            elif isinstance(initial_data[key], dict):
                # Merge nested dictionaries
                for subkey in initial_data[key]:
                    if subkey not in data[key]:
                        data[key][subkey] = initial_data[key][subkey]
        
        return data

    def _handle_corrupted_data(self, error: Exception) -> Dict:
        """Handle corrupted data with backup creation"""
        st.error("🚨 Data file is corrupted or missing! Creating backup and initializing with fresh data.")
        
        # Create backup if file exists
        if os.path.exists(DATA_FILE):
            timestamp = int(time.time())
            backup_file = f"{DATA_FILE}.backup_{timestamp}.json"
            try:
                os.rename(DATA_FILE, backup_file)
                st.warning(f"📦 Your old data was backed up to: {backup_file}")
            except OSError:
                st.error("⚠️ Could not create backup file")
        
        # Create fresh data
        return self._create_initial_data_file()

    def _save_data(self):
        """Save data with error handling"""
        try:
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(st.session_state.data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            st.error(f"❌ Failed to save data: {str(e)}")

    def _get_or_create_tasks_for_day(self, date_str: str) -> Dict:
        """Get or create tasks for a specific day with enhanced template system"""
        if date_str not in st.session_state.data['daily_tasks']:
            daily_routines = {}
            
            # Create tasks from templates
            for name, tasks in st.session_state.data['templates'].items():
                daily_routines[name] = [
                    {
                        "task": t['task'],
                        "done": False,
                        "auto": True,
                        "notes": t.get('notes', ''),
                        "subtasks": [{"sub": s, "done": False} for s in t.get('subtasks', [])],
                        "priority": t.get('priority', 'medium'),
                        "created": datetime.now().isoformat(),
                        "estimated_time": t.get('estimated_time', 15),
                        "category": t.get('category', 'general')
                    } for t in tasks
                ]
            
            # Add custom tasks section
            daily_routines["Custom Tasks"] = []
            st.session_state.data['daily_tasks'][date_str] = daily_routines
            
        return st.session_state.data['daily_tasks'][date_str]

    def _calculate_completion_stats(self, tasks_for_day: Dict) -> Tuple[float, int, int]:
        """Calculate completion statistics for tasks"""
        if not tasks_for_day:
            return 0.0, 0, 0
            
        all_tasks = [task for routine_tasks in tasks_for_day.values() for task in routine_tasks]
        if not all_tasks:
            return 0.0, 0, 0
            
        total = len(all_tasks)
        completed = sum(1 for task in all_tasks if task.get('done', False))
        percent = (completed / total) * 100 if total > 0 else 0.0
        
        return percent, completed, total

    def _calculate_routine_completion_stats(self, tasks_for_day: Dict, routine_name: str) -> Tuple[float, int, int]:
        """Calculate completion statistics for a specific routine"""
        if not tasks_for_day or routine_name not in tasks_for_day:
            return 0.0, 0, 0
        
        routine_tasks = tasks_for_day[routine_name]
        if not routine_tasks:
            return 0.0, 0, 0
            
        total = len(routine_tasks)
        completed = sum(1 for task in routine_tasks if task.get('done', False))
        percent = (completed / total) * 100 if total > 0 else 0.0
        
        return percent, completed, total

    def _update_stats_and_achievements(self, date_str: str):
        """Update all statistics and check achievements"""
        # Update completion stats
        total_completed = 0
        total_tasks = 0
        
        for day_tasks in st.session_state.data['daily_tasks'].values():
            for routine_tasks in day_tasks.values():
                total_tasks += len(routine_tasks)
                total_completed += sum(1 for task in routine_tasks if task.get('done', False))
        
        # Update stats
        stats = st.session_state.data.setdefault('stats', {})
        stats['total_tasks_completed'] = total_completed
        stats['completion_rate'] = (total_completed / total_tasks * 100) if total_tasks > 0 else 0
        
        # Update streak
        self._calculate_and_update_streak()
        
        # Update productivity score
        self._update_productivity_score()
        
        # Check achievements
        self._check_achievements(date_str)
        
        # Save data
        self._save_data()

    def _calculate_and_update_streak(self):
        """Calculate and update current streak"""
        dates_with_completed_tasks = sorted([
            datetime.strptime(d, "%Y-%m-%d").date()
            for d, tasks in st.session_state.data['daily_tasks'].items()
            if self._calculate_completion_stats(tasks)[1] > 0
        ])
        
        if not dates_with_completed_tasks:
            st.session_state.data['stats']['current_streak'] = 0
            return

        today = datetime.now().date()
        streak = 0
        
        # Check from today backwards
        current_date = today
        while current_date in dates_with_completed_tasks or current_date == today:
            # For today, we need to check if there are completed tasks
            if current_date == today:
                today_tasks = st.session_state.data['daily_tasks'].get(today.strftime("%Y-%m-%d"), {})
                if self._calculate_completion_stats(today_tasks)[1] > 0:
                    streak += 1
                else:
                    break
            else:
                streak += 1
            
            current_date -= timedelta(days=1)
        
        stats = st.session_state.data['stats']
        stats['current_streak'] = streak
        stats['longest_streak'] = max(stats.get('longest_streak', 0), streak)

    def _update_productivity_score(self):
        """Calculate productivity score based on various factors"""
        stats = st.session_state.data['stats']
        
        # Base score from completion rate
        completion_score = stats.get('completion_rate', 0) * 0.5
        
        # Streak bonus
        streak_bonus = min(stats.get('current_streak', 0) * 2, 50)
        
        # Achievement bonus
        achievement_bonus = len(st.session_state.data.get('achievements_unlocked', [])) * 5
        
        # Total tasks bonus
        tasks_bonus = min(stats.get('total_tasks_completed', 0) * 0.1, 30)
        
        total_score = completion_score + streak_bonus + achievement_bonus + tasks_bonus
        stats['productivity_score'] = min(total_score, 100)

    def _check_achievements(self, date_str: str):
        """Check and unlock achievements"""
        unlocked = st.session_state.data.get("achievements_unlocked", [])
        stats = st.session_state.data['stats']
        
        # Perfect Day achievement
        if "perfect_day" not in unlocked:
            tasks_for_day = st.session_state.data['daily_tasks'].get(date_str, {})
            percent, _, total_tasks = self._calculate_completion_stats(tasks_for_day)
            if percent == 100 and total_tasks > 0:
                unlocked.append("perfect_day")
                self._unlock_achievement("perfect_day")

        # Task Master achievements
        total_completed = stats.get('total_tasks_completed', 0)
        if "tasks_100" not in unlocked and total_completed >= 100:
            unlocked.append("tasks_100")
            self._unlock_achievement("tasks_100")
            
        if "tasks_500" not in unlocked and total_completed >= 500:
            unlocked.append("tasks_500")
            self._unlock_achievement("tasks_500")

        # Streak achievements
        current_streak = stats.get('current_streak', 0)
        if "streak_7" not in unlocked and current_streak >= 7:
            unlocked.append("streak_7")
            self._unlock_achievement("streak_7")
            
        if "streak_30" not in unlocked and current_streak >= 30:
            unlocked.append("streak_30")
            self._unlock_achievement("streak_30")

        # Template achievements
        if "template_titan" not in unlocked and len(st.session_state.data['templates']) >= 5:
            unlocked.append("template_titan")
            self._unlock_achievement("template_titan")

        st.session_state.data["achievements_unlocked"] = list(set(unlocked))

    def _unlock_achievement(self, achievement_id: str):
        """Handle achievement unlocking with rewards"""
        achievement = ACHIEVEMENTS[achievement_id]
        
        # Add points
        st.session_state.data['stats']['total_points'] += achievement['points']
        
        # Show celebration
        st.balloons()
        st.toast(f"🎉 Achievement Unlocked: {achievement['name']}! +{achievement['points']} points", icon=achievement['icon'])
        
        # Play sound (if browser supports it)
        st.markdown(f"""
            <audio autoplay>
                <source src="https://assets.mixkit.co/sfx/preview/mixkit-achievement-bell-600.mp3" type="audio/mpeg">
            </audio>
        """, unsafe_allow_html=True)

    def _create_progress_donut(self, completed: int, total: int) -> Optional[go.Figure]:
        """Create a progress donut chart"""
        if total == 0:
            return None
        
        remaining = total - completed
        colors = ['#00D26A', '#FF6B6B']  # Green for completed, Red for remaining
        
        fig = go.Figure(data=[go.Pie(
            values=[completed, remaining],
            hole=.7,
            marker_colors=colors,
            textinfo='none',
            hoverinfo='none',
            direction='clockwise',
            sort=False
        )])
        
        fig.update_layout(
            showlegend=False,
            width=60,
            height=60,
            margin=dict(l=0, r=0, t=0, b=0),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        return fig

    def run(self):
        """Main application runner"""
        # Update stats on every run
        self._calculate_and_update_streak()
        
        # Enhanced sidebar
        with st.sidebar:
            self._render_sidebar()
        
        # Main content based on current view
        if st.session_state.current_view == 'dashboard':
            self.render_dashboard()
        elif st.session_state.current_view == 'templates':
            self.render_template_manager()
        elif st.session_state.current_view == 'analytics':
            self.render_analytics()
        elif st.session_state.current_view == 'settings':
            self.render_settings()

    def _render_sidebar(self):
        """Render enhanced sidebar"""
        st.markdown("""
            <div style='text-align: center; padding: 10px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
            border-radius: 10px; color: white; margin-bottom: 20px;'>
                <h1 style='margin: 0; font-size: 24px;'>🚀 Routine Tracker Pro</h1>
                <p style='margin: 0; opacity: 0.9;'>Build Better Habits</p>
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Navigation
        view_options = {
            "📊 Dashboard": "dashboard",
            "🛠️ Templates": "templates", 
            "📈 Analytics": "analytics",
            "⚙️ Settings": "settings"
        }
        
        current_view = st.session_state.current_view
        for display_name, view_id in view_options.items():
            if st.button(display_name, use_container_width=True, 
                        type="primary" if current_view == view_id else "secondary"):
                st.session_state.current_view = view_id
                st.rerun()
        
        st.markdown("---")
        
        # Today's progress
        today_str = datetime.now().strftime("%Y-%m-%d")
        tasks_today = self._get_or_create_tasks_for_day(today_str)
        percent, completed, total = self._calculate_completion_stats(tasks_today)
        
        st.subheader("Today's Progress")
        st.progress(percent/100)
        st.caption(f"**{completed}/{total}** tasks completed ({int(percent)}%)")
        
        # Quick stats
        stats = st.session_state.data['stats']
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Streak", f"{stats.get('current_streak', 0)} days")
        with col2:
            st.metric("Points", stats.get('total_points', 0))
        
        st.markdown("---")
        st.caption(f"👋 Welcome, {st.session_state.data['user_profile']['name']}!")
        st.caption(f"Last updated: {datetime.now().strftime('%H:%M')}")

    def render_dashboard(self):
        """Render the main dashboard"""
        # Header with enhanced navigation
        col1, col2, col3, col4 = st.columns([1, 2, 1, 1])
        
        with col1:
            if st.button("◀️ Prev", use_container_width=True, help="Previous day"):
                st.session_state.selected_date -= timedelta(days=1)
                st.rerun()
                
        with col2:
            selected_date = st.session_state.selected_date
            date_display = selected_date.strftime('%A, %B %d, %Y')
            st.title(f"📊 {date_display}")
            
            is_today = selected_date == datetime.now().date()
            if is_today:
                st.success("🎯 Today's Tasks")
            elif selected_date < datetime.now().date():
                st.info("📖 Past Day")
            else:
                st.warning("🔮 Future Day")
                
        with col3:
            if selected_date < datetime.now().date():
                if st.button("Next ▶️", use_container_width=True, help="Next day"):
                    st.session_state.selected_date += timedelta(days=1)
                    st.rerun()
                    
        with col4:
            if st.button("📅 Today", use_container_width=True, help="Go to today"):
                st.session_state.selected_date = datetime.now().date()
                st.rerun()

        # Enhanced metrics cards
        date_str = st.session_state.selected_date.strftime("%Y-%m-%d")
        tasks_for_day = self._get_or_create_tasks_for_day(date_str)
        percent, completed, total = self._calculate_completion_stats(tasks_for_day)
        stats = st.session_state.data['stats']

        metric_cols = st.columns(4)
        metrics_data = [
            ("Completion", f"{int(percent)}%", f"{completed}/{total} tasks", "📈", f"{percent:.1f}%"),
            ("Productivity", f"{int(stats['productivity_score'])}%", "Overall score", "⚡", f"{stats['productivity_score']:.0f}%"),
            ("Current Streak", f"{stats['current_streak']} days", f"Best: {stats['longest_streak']} days", "🔥", f"{stats['current_streak']} days"),
            ("Total Points", f"{stats['total_points']}", "Achievement points", "⭐", f"{stats['total_points']} pts")
        ]

        for col, (title, value, desc, emoji, short_value) in zip(metric_cols, metrics_data):
            with col:
                self._metric_card(title, value, desc, emoji, short_value)

        st.divider()

        # Enhanced achievements section
        st.subheader("🏆 Achievements & Progress")
        unlocked = st.session_state.data.get("achievements_unlocked", [])
        
        if unlocked:
            # Show unlocked achievements
            st.write("**Unlocked Achievements:**")
            achievement_cols = st.columns(4)
            for idx, ach_id in enumerate(unlocked[:4]):  # Show first 4
                ach = ACHIEVEMENTS[ach_id]
                with achievement_cols[idx]:
                    self._achievement_card(ach['icon'], ach['name'], ach['desc'], False, ach['points'])
            
            # Show progress on next achievements
            st.write("**Next Goals:**")
            self._render_achievement_progress()
        else:
            st.info("🌟 Complete tasks to unlock your first achievement! Every small step counts. 🎯")

        st.divider()

        # Enhanced calendar section with tabs
        st.header("🗓️ Progress Calendar")
        
        # Calendar navigation
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if st.button("⬅️ Previous Month", use_container_width=True, key="prev_month_main"):
                self._navigate_month(-1)
        with col2:
            st.subheader(st.session_state.current_month.strftime("%B %Y"))
        with col3:
            if st.button("Next Month ➡️", use_container_width=True, key="next_month_main"):
                self._navigate_month(1)

        # Tabbed calendar views
        routine_names = ["Overall"] + list(st.session_state.data['templates'].keys()) + ["Custom Tasks"]
        calendar_tabs = st.tabs([f"📅 {name}" for name in routine_names])

        for i, tab in enumerate(calendar_tabs):
            with tab:
                self._render_calendar_view(routine_names[i])

        st.divider()

        # Enhanced task management
        st.header(f"📝 Tasks for {st.session_state.selected_date.strftime('%A, %B %d, %Y')}")
        
        if not any(len(tasks) > 0 for tasks in tasks_for_day.values()):
            st.info("""
            🌟 **Welcome to your fresh start!** 
            
            *No tasks for today yet. Here's how to get started:*
            - 📝 **Add quick tasks** using the form below
            - 🛠️ **Create templates** for recurring routines  
            - 🎯 **Set up your morning/evening routines**
            - ✅ **Start tracking your progress!**
            """)
        else:
            for routine, tasks in tasks_for_day.items():
                if tasks:
                    completed_count = sum(1 for t in tasks if t['done'])
                    with st.expander(f"{routine} ({completed_count}/{len(tasks)})", expanded=True):
                        self._render_task_list(date_str, routine, tasks)

        # Enhanced quick add task
        st.divider()
        self._quick_add_task(date_str)

        # Modals
        if st.session_state.show_edit_modal:
            self.render_edit_modal()
            
        if st.session_state.editing_template_task is not None:
            self.render_template_edit_modal()

    def _navigate_month(self, direction: int):
        """Navigate to previous or next month"""
        current = st.session_state.current_month
        if direction == -1:  # Previous month
            st.session_state.current_month = (current.replace(day=1) - timedelta(days=1)).replace(day=1)
        else:  # Next month
            st.session_state.current_month = (current.replace(day=28) + timedelta(days=4)).replace(day=1)
        st.rerun()

    def _render_calendar_view(self, routine_name: str):
        """Render calendar view for a specific routine"""
        month_cal = calendar.monthcalendar(st.session_state.current_month.year, st.session_state.current_month.month)
        
        # Day headers
        cols = st.columns(7)
        for i, day in enumerate(WEEKDAYS):
            with cols[i]:
                st.markdown(f"<div style='text-align: center; font-weight: bold; padding: 8px;'>{day}</div>", unsafe_allow_html=True)

        # Calendar days
        for week in month_cal:
            cols = st.columns(7)
            for i, day_num in enumerate(week):
                with cols[i]:
                    if day_num != 0:
                        day_date = datetime(
                            st.session_state.current_month.year, 
                            st.session_state.current_month.month, 
                            day_num
                        ).date()
                        
                        tasks_on_day = st.session_state.data['daily_tasks'].get(day_date.strftime("%Y-%m-%d"), {})
                        
                        if routine_name == "Overall":
                            percent, completed, total = self._calculate_completion_stats(tasks_on_day)
                        else:
                            percent, completed, total = self._calculate_routine_completion_stats(tasks_on_day, routine_name)

                        is_selected = day_date == st.session_state.selected_date
                        is_today = day_date == datetime.now().date()
                        
                        # Enhanced button styling
                        button_type = "primary" if is_selected else "secondary"
                        button_label = f"**{day_num}**" if is_today else str(day_num)
                        
                        if st.button(button_label, key=f"cal-{routine_name}-{day_date}", 
                                   use_container_width=True, type=button_type):
                            st.session_state.selected_date = day_date
                            st.rerun()

                        # Progress visualization
                        if total > 0:
                            donut_fig = self._create_progress_donut(completed, total)
                            if donut_fig:
                                st.plotly_chart(donut_fig, use_container_width=True, 
                                              key=f"donut-{routine_name}-{day_date}")
                            elif completed > 0:
                                st.markdown(f"<div style='text-align: center; color: green;'>✓</div>", 
                                          unsafe_allow_html=True)

    def _render_achievement_progress(self):
        """Render achievement progress bars"""
        stats = st.session_state.data['stats']
        unlocked = st.session_state.data.get("achievements_unlocked", [])
        
        # Next achievable goals
        next_goals = [
            ("Complete 100 tasks", stats['total_tasks_completed'], 100, "tasks_100"),
            ("7-day streak", stats['current_streak'], 7, "streak_7"),
            ("5 templates", len(st.session_state.data['templates']), 5, "template_titan")
        ]
        
        for goal_name, current, target, achievement_id in next_goals:
            if achievement_id not in unlocked:
                progress = min(current / target, 1.0)
                st.write(f"**{goal_name}**")
                st.progress(progress)
                st.caption(f"{current}/{target} ({int(progress*100)}%)")
                st.markdown("---")

    def _metric_card(self, title: str, value: str, description: str, emoji: str, short_value: str):
        """Render a metric card with enhanced styling"""
        st.markdown(f"""
            <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
            padding: 20px; border-radius: 12px; color: white; text-align: center; margin: 5px; 
            box-shadow: 0 4px 6px rgba(0,0,0,0.1); transition: transform 0.2s;">
                <div style="font-size: 24px; margin-bottom: 8px;">{emoji}</div>
                <div style="font-size: 28px; font-weight: bold; margin-bottom: 5px;">{value}</div>
                <div style="font-size: 14px; opacity: 0.9;">{title}</div>
                <div style="font-size: 12px; opacity: 0.7; margin-top: 5px;">{description}</div>
            </div>
        """, unsafe_allow_html=True)

    def _achievement_card(self, icon: str, name: str, desc: str, locked: bool = False, points: int = 0):
        """Render an achievement card"""
        bg_color = "#2D3748" if locked else "linear-gradient(135deg, #667eea 0%, #764ba2 100%)"
        opacity = "0.6" if locked else "1"
        lock_icon = "🔒 " if locked else ""
        points_text = f" (+{points})" if points > 0 else ""

        st.markdown(f"""
            <div style="background: {bg_color}; padding: 15px; border-radius: 10px; 
            color: white; text-align: center; margin: 5px; opacity: {opacity};
            box-shadow: 0 2px 4px rgba(0,0,0,0.2);">
                <div style="font-size: 24px; margin-bottom: 8px;">{lock_icon}{icon}</div>
                <div style="font-size: 14px; font-weight: bold; margin-bottom: 5px;">{name}{points_text}</div>
                <div style="font-size: 11px; opacity: 0.8;">{desc}</div>
            </div>
        """, unsafe_allow_html=True)

    def _render_task_list(self, date_str: str, routine: str, tasks: List[Dict]):
        """Render task list with enhanced features"""
        for i, task in enumerate(tasks):
            task_col1, task_col2, task_col3, task_col4, task_col5, task_col6 = st.columns([1, 8, 1, 1, 1, 1])
            
            with task_col1:
                # Task completion checkbox
                if st.checkbox("", task.get('done', False), 
                             key=f"task-{date_str}-{routine}-{i}", 
                             label_visibility="collapsed"):
                    task['done'] = not task['done']
                    self._update_stats_and_achievements(date_str)
            
            with task_col2:
                # Task display with enhanced styling
                task_style = "text-decoration: line-through; color: #888;" if task['done'] else "font-weight: 500;"
                priority = task.get('priority', 'medium')
                priority_color = {
                    'high': '#FF6B6B',
                    'medium': '#4ECDC4', 
                    'low': '#45B7D1'
                }.get(priority, '#4ECDC4')
                
                st.markdown(f"""
                    <div style="{task_style}">
                        <span style="color: {priority_color}; font-weight: bold;">[{priority.upper()}]</span> {task['task']}
                    </div>
                """, unsafe_allow_html=True)
                
                # Task notes
                if task.get('notes'):
                    st.caption(f"📝 {task['notes']}")
                
                # Subtasks
                if task.get('subtasks'):
                    subtasks_done = sum(1 for stask in task['subtasks'] if stask.get('done', False))
                    with st.expander(f"🔹 Subtasks ({subtasks_done}/{len(task['subtasks'])})"):
                        for j, subtask in enumerate(task['subtasks']):
                            sub_col1, sub_col2 = st.columns([1, 10])
                            with sub_col1:
                                if st.checkbox("", value=subtask.get('done', False),
                                             key=f"sub-{date_str}-{routine}-{i}-{j}",
                                             label_visibility="collapsed"):
                                    subtask['done'] = not subtask['done']
                                    self._update_stats_and_achievements(date_str)
                            with sub_col2:
                                sub_style = "text-decoration: line-through; color: #888;" if subtask.get('done', False) else ""
                                st.markdown(f"<span style='{sub_style}'>{subtask['sub']}</span>", unsafe_allow_html=True)
            
            with task_col3:
                if task.get('auto'):
                    st.markdown("🔄", help="Auto-generated from template")
            
            with task_col4:
                if st.button("✏️", key=f"edit-{date_str}-{routine}-{i}", help="Edit task"):
                    st.session_state.editing_task = (date_str, routine, i)
                    st.session_state.show_edit_modal = True
                    st.rerun()
            
            with task_col5:
                if i > 0 and st.button("⬆️", key=f"up-{date_str}-{routine}-{i}", help="Move up"):
                    tasks[i], tasks[i-1] = tasks[i-1], tasks[i]
                    self._save_data()
                    st.rerun()
            
            with task_col6:
                if st.button("🗑️", key=f"delete-{date_str}-{routine}-{i}", help="Delete task"):
                    if st.session_state.get('delete_confirm') == (date_str, routine, i):
                        tasks.pop(i)
                        self._update_stats_and_achievements(date_str)
                        st.session_state.delete_confirm = None
                        st.success("Task deleted successfully!")
                        st.rerun()
                    else:
                        st.session_state.delete_confirm = (date_str, routine, i)
                        st.warning("Click delete again to confirm")
                        st.rerun()

        # Delete confirmation
        if st.session_state.get('delete_confirm'):
            del_date, del_routine, del_index = st.session_state.delete_confirm
            if del_date == date_str and del_routine == routine:
                st.warning("⚠️ Are you sure you want to delete this task?")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("✅ Confirm Delete", use_container_width=True):
                        tasks.pop(del_index)
                        self._update_stats_and_achievements(date_str)
                        st.session_state.delete_confirm = None
                        st.rerun()
                with col2:
                    if st.button("❌ Cancel", use_container_width=True):
                        st.session_state.delete_confirm = None
                        st.rerun()

    def _quick_add_task(self, date_str: str):
        """Enhanced quick add task form"""
        with st.form(key="quick_add_task", clear_on_submit=True):
            st.subheader("➕ Quick Add Task")
            
            col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
            
            with col1:
                new_task = st.text_input("Task description", placeholder="What do you want to accomplish?")
            
            with col2:
                all_routines = list(st.session_state.data['daily_tasks'].get(date_str, {}).keys())
                if not all_routines:
                    st.session_state.data['daily_tasks'][date_str] = self._get_or_create_tasks_for_day(date_str)
                    all_routines = list(st.session_state.data['daily_tasks'][date_str].keys())
                routine_choice = st.selectbox("Routine", all_routines)
            
            with col3:
                priority = st.selectbox("Priority", ["high", "medium", "low"], format_func=lambda x: x.title())
            
            with col4:
                if st.form_submit_button("🚀 Add", use_container_width=True) and new_task:
                    new_task_data = {
                        "task": new_task, 
                        "done": False, 
                        "auto": False, 
                        "notes": "", 
                        "subtasks": [],
                        "priority": priority,
                        "created": datetime.now().isoformat(),
                        "estimated_time": 15,
                        "category": "custom"
                    }
                    st.session_state.data['daily_tasks'][date_str][routine_choice].append(new_task_data)
                    self._save_data()
                    st.success(f"✅ Task added to {routine_choice}!")
                    st.rerun()

    # ... (rest of the methods for modals, template manager, analytics, settings would follow similar patterns)

    def load_styling(self):
        """Load CSS styling based on theme"""
        theme = st.session_state.data.get('settings', {}).get('theme', 'Light')
        
        if theme == 'Dark':
            css = """
            <style>
                .stApp { 
                    background-color: #0E1117; 
                    color: #FAFAFA; 
                }
                .main .block-container { 
                    background-color: #0E1117; 
                }
                h1, h2, h3, h4, h5, h6, .stMarkdown { 
                    color: #FAFAFA !important; 
                }
                .stMetric { 
                    background-color: #1A1C2A; 
                    border: 1px solid #3D3D3D; 
                    border-radius: 10px; 
                    padding: 15px; 
                }
                .stExpander { 
                    background-color: #262730; 
                    border: 1px solid #3D3D3D; 
                    border-radius: 10px; 
                }
                .stButton>button { 
                    border-radius: 8px; 
                    border: 1px solid #3D3D3D; 
                }
            </style>
            """
        else:
            css = """
            <style>
                .stApp { 
                    background-color: #F0F2F6; 
                    color: #1E2A38; 
                }
                .main .block-container { 
                    background-color: #F0F2F6; 
                }
                h1, h2, h3, h4, h5, h6, .stMarkdown { 
                    color: #1E2A38 !important; 
                }
                .stMetric { 
                    background-color: #FFFFFF; 
                    border: 1px solid #E6E6E6; 
                    border-radius: 10px; 
                    padding: 15px; 
                }
                .stExpander { 
                    background-color: #FFFFFF; 
                    border: 1px solid #E6E6E6; 
                    border-radius: 10px; 
                }
                .stButton>button { 
                    border-radius: 8px; 
                    border: 1px solid #E6E6E6; 
                }
            </style>
            """
        
        st.markdown(css, unsafe_allow_html=True)

# Note: The remaining methods (render_edit_modal, render_template_edit_modal, 
# render_template_manager, render_analytics, render_settings) would be implemented
# with similar enhancements for completeness.

if __name__ == "__main__":
    app = RoutineTracker()
    app.run()