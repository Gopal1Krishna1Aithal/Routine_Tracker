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
import numpy as np

# --- Constants ---
DATA_FILE = 'data.json'
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

class DataManager:
    def __init__(self, data_file):
        self.data_file = data_file
        self._ensure_data_file()
    
    def _get_initial_data(self):
        return {
            "routines": {
                "🌅 Morning Routine": [
                    {"task": "Brush teeth", "done": False, "time_estimate": 5},
                    {"task": "Drink water", "done": False, "time_estimate": 2},
                    {"task": "Exercise", "done": False, "time_estimate": 30},
                    {"task": "Meditate", "done": False, "time_estimate": 10}
                ],
                "🌙 Evening Routine": [
                    {"task": "Plan tomorrow", "done": False, "time_estimate": 10},
                    {"task": "Read book", "done": False, "time_estimate": 20},
                    {"task": "Skincare", "done": False, "time_estimate": 5}
                ]
            },
            "daily_tasks": {},
            "stats": {
                "total_tasks_completed": 0,
                "current_streak": 0,
                "longest_streak": 0,
                "last_streak_check": None,
                "total_time_saved": 0,
                "perfect_days": 0
            },
            "goals": {
                "daily_target": 70,
                "weekly_target": 5,
                "monthly_target": 20
            },
            "notes": {},
            "backup_days": []
        }
    
    def _ensure_data_file(self):
        if not os.path.exists(self.data_file):
            self.save_data(self._get_initial_data())
    
    def load_data(self):
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return self._ensure_data_structure(data)
        except Exception as e:
            st.error(f"Error loading data: {str(e)}")
            return self._get_initial_data()
    
    def _ensure_data_structure(self, data):
        initial_data = self._get_initial_data()
        
        for key in initial_data:
            if key not in data:
                data[key] = initial_data[key]
            elif isinstance(initial_data[key], dict):
                for subkey in initial_data[key]:
                    if subkey not in data[key]:
                        data[key][subkey] = initial_data[key][subkey]
        
        # FIX: Remove "General Tasks" from routines if it exists
        if "routines" in data and "General Tasks" in data["routines"]:
            del data["routines"]["General Tasks"]
        
        # FIX: Ensure weekly_target doesn't exceed 7
        if "goals" in data and data["goals"].get("weekly_target", 0) > 7:
            data["goals"]["weekly_target"] = 7
        
        return data
    
    def save_data(self, data):
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            st.error(f"Failed to save data: {str(e)}")

class RoutineTracker:
    def __init__(self):
        st.set_page_config(
            layout="wide",
            page_title="Routine Tracker Pro",
            page_icon="✅",
            initial_sidebar_state="expanded"
        )
        
        self.data_manager = DataManager(DATA_FILE)
        self._init_session_state()
    
    def _init_session_state(self):
        defaults = {
            'selected_date': datetime.now().date(),
            'current_month': datetime.now().date(),
            'current_view': 'dashboard',
            'editing_routine': None,
            'new_routine_name': '',
            'new_task_text': '',
            'show_routine_editor': False,
            'focus_mode': False,
            'quick_note': '',
            'backup_date': datetime.now().date()
        }
        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value
    
    def run(self):
        if 'data' not in st.session_state:
            st.session_state.data = self.data_manager.load_data()
        
        self._render_sidebar()
        self._render_main_content()
    
    def _render_sidebar(self):
        with st.sidebar:
            st.title("🚀 Routine Tracker Pro")
            st.markdown("---")
            
            # Navigation
            view_options = {
                "📊 Dashboard": "dashboard",
                "🛠️ Manage Routines": "routines",
                "📈 Analytics": "analytics",
                "🎯 Goals": "goals",
                "📝 Notes": "notes",
                "🔄 Backup": "backup"
            }
            
            current_view = st.session_state.current_view
            for display_name, view_id in view_options.items():
                if st.button(display_name, use_container_width=True, 
                            type="primary" if current_view == view_id else "secondary"):
                    st.session_state.current_view = view_id
                    st.rerun()
            
            st.markdown("---")
            
            # Today's overall progress
            today_str = datetime.now().strftime("%Y-%m-%d")
            all_tasks_today = self._get_all_tasks_for_day(today_str)
            completed = len([task for task in all_tasks_today if task['done']])
            total = len(all_tasks_today)
            percent = (completed / total * 100) if total > 0 else 0
            
            st.subheader("📊 Today's Progress")
            st.progress(percent/100)
            st.caption(f"**{completed}/{total}** tasks completed")
            
            # Time estimate
            total_time = sum(task.get('time_estimate', 0) for task in all_tasks_today if not task['done'])
            if total_time > 0:
                st.caption(f"⏱️ **{total_time}min** remaining")
            
            # Routine-wise progress
            st.subheader("🏃 Routine Progress")
            routines = st.session_state.data['routines']
            for routine_name in routines:
                routine_tasks = self._get_routine_tasks_for_day(today_str, routine_name)
                completed = len([task for task in routine_tasks if task['done']])
                total = len(routine_tasks)
                if total > 0:
                    st.caption(f"{routine_name}: **{completed}/{total}**")
            
            # Stats
            stats = st.session_state.data['stats']
            col1, col2 = st.columns(2)
            with col1:
                st.metric("🔥 Streak", f"{stats.get('current_streak', 0)}d")
            with col2:
                st.metric("✅ Total", stats.get('total_tasks_completed', 0))
            
            # NEW FEATURE: Quick actions
            st.markdown("---")
            st.subheader("⚡ Quick Actions")
            if st.button("🎯 Focus Mode", use_container_width=True):
                st.session_state.focus_mode = not st.session_state.focus_mode
                st.rerun()
            
            if st.button("🔄 Refresh Data", use_container_width=True):
                st.rerun()
            
            st.markdown("---")
            st.caption(f"🕒 {datetime.now().strftime('%H:%M')}")
    
    def _get_routine_tasks_for_day(self, date_str, routine_name):
        """Get tasks for a specific routine on a specific day"""
        if date_str not in st.session_state.data['daily_tasks']:
            self._initialize_day(date_str)
        
        daily_data = st.session_state.data['daily_tasks'][date_str]
        
        # If it's a list (old format), convert to dict
        if isinstance(daily_data, list):
            # Convert old list format to new dict format
            st.session_state.data['daily_tasks'][date_str] = {}
            for routine in st.session_state.data['routines']:
                self._populate_routine_for_day(date_str, routine)
            daily_data = st.session_state.data['daily_tasks'][date_str]
        
        if routine_name not in daily_data:
            # Auto-populate from routine template
            self._populate_routine_for_day(date_str, routine_name)
        
        return daily_data[routine_name]
    
    def _get_all_tasks_for_day(self, date_str):
        """Get all tasks across all routines for a day"""
        if date_str not in st.session_state.data['daily_tasks']:
            self._initialize_day(date_str)
        
        all_tasks = []
        daily_data = st.session_state.data['daily_tasks'][date_str]
        
        # FIX: Check if daily_data is a list or dict and handle both
        if isinstance(daily_data, dict):
            for routine_tasks in daily_data.values():
                all_tasks.extend(routine_tasks)
        else:  # It's a list (old format)
            all_tasks = daily_data  # Just return the list directly
        
        return all_tasks
    
    def _initialize_day(self, date_str):
        """Initialize a new day with all routines"""
        st.session_state.data['daily_tasks'][date_str] = {}  # Make sure it's a dict
        for routine_name in st.session_state.data['routines']:
            self._populate_routine_for_day(date_str, routine_name)
        self.data_manager.save_data(st.session_state.data)
    
    def _populate_routine_for_day(self, date_str, routine_name):
        """Populate routine tasks for a specific day"""
        routine_template = st.session_state.data['routines'][routine_name]
        daily_tasks = []
        
        for task_template in routine_template:
            daily_tasks.append({
                "task": task_template['task'],
                "done": False,
                "from_template": True,
                "time_estimate": task_template.get('time_estimate', 0)
            })
        
        st.session_state.data['daily_tasks'][date_str][routine_name] = daily_tasks
    
    def _can_edit_date(self, date):
        """Check if user can edit tasks for this date"""
        today = datetime.now().date()
        return date <= today
    
    def _update_streak(self):
        """Update streak based on today's completion"""
        stats = st.session_state.data['stats']
        today = datetime.now().date()
        today_str = today.strftime("%Y-%m-%d")
        
        all_tasks_today = self._get_all_tasks_for_day(today_str)
        completed_today = len([task for task in all_tasks_today if task['done']]) > 0
        
        yesterday_str = (today - timedelta(days=1)).strftime("%Y-%m-%d")
        all_tasks_yesterday = self._get_all_tasks_for_day(yesterday_str)
        completed_yesterday = len([task for task in all_tasks_yesterday if task['done']]) > 0
        
        current_streak = stats.get('current_streak', 0)
        
        if completed_today:
            if completed_yesterday or current_streak == 0:
                stats['current_streak'] = current_streak + 1
            else:
                stats['current_streak'] = 1
            
            # NEW FEATURE: Track perfect days
            if len([task for task in all_tasks_today if task['done']]) == len(all_tasks_today) and len(all_tasks_today) > 0:
                stats['perfect_days'] = stats.get('perfect_days', 0) + 1
        else:
            # Break streak if no tasks completed and it's late
            current_time = datetime.now()
            if current_time.hour >= 22:  # After 10 PM
                stats['current_streak'] = 0
        
        stats['longest_streak'] = max(stats.get('longest_streak', 0), stats['current_streak'])
    
    def _render_dashboard(self):
        # NEW FEATURE: Focus Mode
        if st.session_state.focus_mode:
            self._render_focus_mode()
            return
        
        # Header with date navigation
        col1, col2, col3, col4 = st.columns([1, 2, 1, 1])
        
        with col1:
            if st.button("◀️ Prev", use_container_width=True):
                st.session_state.selected_date -= timedelta(days=1)
                st.rerun()
                
        with col2:
            selected_date = st.session_state.selected_date
            date_display = selected_date.strftime('%A, %B %d, %Y')
            st.title(f"📅 {date_display}")
            
            # Overall progress bar
            date_str = selected_date.strftime("%Y-%m-%d")
            all_tasks = self._get_all_tasks_for_day(date_str)
            completed = len([task for task in all_tasks if task['done']])
            total = len(all_tasks)
            percent = (completed / total * 100) if total > 0 else 0
            
            st.progress(percent/100)
            st.caption(f"**Overall: {completed}/{total} tasks completed** ({int(percent)}%)")
            
            # NEW FEATURE: Time estimate
            remaining_time = sum(task.get('time_estimate', 0) for task in all_tasks if not task['done'])
            if remaining_time > 0:
                st.caption(f"⏱️ Estimated time remaining: **{remaining_time} minutes**")
            
            # Edit permissions
            can_edit = self._can_edit_date(selected_date)
            if not can_edit:
                st.warning("🔒 You can only edit today's and past dates")
            elif selected_date == datetime.now().date():
                st.success("🎯 Today's routines - complete tasks to maintain streak!")
            else:
                st.info("📖 Viewing past date")
                
        with col3:
            if st.button("Next ▶️", use_container_width=True):
                st.session_state.selected_date += timedelta(days=1)
                st.rerun()
                
        with col4:
            if st.button("📅 Today", use_container_width=True):
                st.session_state.selected_date = datetime.now().date()
                st.rerun()

        st.divider()

        # NEW FEATURE: Daily note
        self._render_daily_note(date_str)

        # Routine-wise task management
        selected_date = st.session_state.selected_date
        date_str = selected_date.strftime("%Y-%m-%d")
        can_edit = self._can_edit_date(selected_date)
        
        routines = st.session_state.data['routines']
        for routine_name in routines:
            self._render_routine_section(date_str, routine_name, can_edit)

        # NEW FEATURE: General Tasks (manual only - no auto-population)
        self._render_general_tasks_section(date_str, can_edit)

        st.divider()

        # Calendar Section
        st.subheader("🗓️ Calendar Views")
        
        # Overall Calendar
        with st.expander("📊 Overall Calendar - All Routines", expanded=True):
            self._render_overall_calendar()
        
        # Individual Routine Calendars
        for routine_name in routines:
            with st.expander(f"📈 {routine_name} Calendar", expanded=False):
                self._render_routine_calendar(routine_name)

    def _render_focus_mode(self):
        """NEW FEATURE: Minimal distraction-free interface"""
        st.markdown("<h1 style='text-align: center;'>🎯 Focus Mode</h1>", unsafe_allow_html=True)
        
        today_str = datetime.now().strftime("%Y-%m-%d")
        all_tasks = self._get_all_tasks_for_day(today_str)
        incomplete_tasks = [task for task in all_tasks if not task['done']]
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.subheader("Current Tasks")
            for i, task in enumerate(incomplete_tasks):
                col_a, col_b = st.columns([4, 1])
                with col_a:
                    st.write(f"**{task['task']}**")
                    if task.get('time_estimate'):
                        st.caption(f"⏱️ {task['time_estimate']} min")
                with col_b:
                    if st.button("✅ Done", key=f"focus_{i}", use_container_width=True):
                        task['done'] = True
                        st.session_state.data['stats']['total_tasks_completed'] += 1
                        self._update_streak()
                        self.data_manager.save_data(st.session_state.data)
                        st.rerun()
        
        with col2:
            st.subheader("Progress")
            completed = len([task for task in all_tasks if task['done']])
            total = len(all_tasks)
            percent = (completed / total * 100) if total > 0 else 0
            
            st.metric("Completed", f"{completed}/{total}")
            st.progress(percent/100)
            
            if st.button("Exit Focus Mode", use_container_width=True):
                st.session_state.focus_mode = False
                st.rerun()

    def _render_daily_note(self, date_str):
        """NEW FEATURE: Daily notes/journal"""
        notes = st.session_state.data.get('notes', {})
        current_note = notes.get(date_str, "")
        
        with st.expander("📝 Daily Notes", expanded=False):
            new_note = st.text_area("Today's notes:", value=current_note, 
                                  placeholder="Write your thoughts, ideas, or reflections for today...",
                                  height=100)
            
            if new_note != current_note:
                st.session_state.data.setdefault('notes', {})[date_str] = new_note
                self.data_manager.save_data(st.session_state.data)
                st.success("Note saved!")

    def _render_routine_section(self, date_str, routine_name, can_edit):
        """Render a section for a specific routine"""
        tasks = self._get_routine_tasks_for_day(date_str, routine_name)
        completed = len([task for task in tasks if task['done']])
        total = len(tasks)
        
        with st.expander(f"{routine_name} ({completed}/{total})", expanded=True):
            if not tasks:
                st.info("No tasks in this routine")
            else:
                for i, task in enumerate(tasks):
                    self._render_task_item(date_str, routine_name, i, task, can_edit)
            
            # Add task to routine for this day only
            if can_edit:
                with st.form(key=f"add_task_{routine_name}_{date_str}", clear_on_submit=True):
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        new_task = st.text_input("Add temporary task:", 
                                               placeholder="Task for today only...",
                                               key=f"new_task_{routine_name}")
                    with col2:
                        time_est = st.number_input("Min", min_value=1, max_value=120, value=15, 
                                                 key=f"time_{routine_name}", label_visibility="collapsed")
                    with col3:
                        if st.form_submit_button("➕ Add", use_container_width=True) and new_task:
                            tasks.append({
                                "task": new_task,
                                "done": False,
                                "from_template": False,
                                "time_estimate": time_est
                            })
                            self.data_manager.save_data(st.session_state.data)
                            st.rerun()

    def _render_general_tasks_section(self, date_str, can_edit):
        """Render section for general tasks (manual addition only)"""
        # NEW FEATURE: General tasks are manual only, not auto-populated
        if "General Tasks" not in st.session_state.data['daily_tasks'].get(date_str, {}):
            st.session_state.data['daily_tasks'][date_str]["General Tasks"] = []
        
        general_tasks = st.session_state.data['daily_tasks'][date_str]["General Tasks"]
        completed = len([task for task in general_tasks if task['done']])
        total = len(general_tasks)
        
        with st.expander(f"📦 General Tasks ({completed}/{total})", expanded=True):
            if not general_tasks:
                st.info("No general tasks for today. Add some below!")
            else:
                for i, task in enumerate(general_tasks):
                    self._render_task_item(date_str, "General Tasks", i, task, can_edit)
            
            # Add general task
            if can_edit:
                with st.form(key=f"add_general_{date_str}", clear_on_submit=True):
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        new_task = st.text_input("Add general task:", 
                                               placeholder="One-time task...",
                                               key="new_general_task")
                    with col2:
                        time_est = st.number_input("Minutes", min_value=1, max_value=120, value=15,
                                                 key="gen_time", label_visibility="collapsed")
                    with col3:
                        if st.form_submit_button("➕ Add Task", use_container_width=True) and new_task:
                            general_tasks.append({
                                "task": new_task,
                                "done": False,
                                "from_template": False,
                                "time_estimate": time_est
                            })
                            self.data_manager.save_data(st.session_state.data)
                            st.rerun()

    def _render_task_item(self, date_str, routine_name, task_index, task, can_edit):
        """Render a single task item"""
        col1, col2, col3, col4 = st.columns([1, 5, 1, 1])
        
        with col1:
            # Completion button
            if can_edit:
                if st.button("✅", key=f"complete-{date_str}-{routine_name}-{task_index}", 
                           help="Mark as completed", disabled=task['done']):
                    if not task['done']:
                        task['done'] = True
                        st.session_state.data['stats']['total_tasks_completed'] = \
                            st.session_state.data['stats'].get('total_tasks_completed', 0) + 1
                        
                        # NEW FEATURE: Track time saved
                        time_saved = task.get('time_estimate', 0)
                        if time_saved > 0:
                            st.session_state.data['stats']['total_time_saved'] = \
                                st.session_state.data['stats'].get('total_time_saved', 0) + time_saved
                        
                        # Update streak if it's today
                        if st.session_state.selected_date == datetime.now().date():
                            self._update_streak()
                        
                        self.data_manager.save_data(st.session_state.data)
                        st.rerun()
            else:
                st.button("✅", key=f"complete-{date_str}-{routine_name}-{task_index}", disabled=True)
        
        with col2:
            # Task display
            task_style = "text-decoration: line-through; color: #888;" if task['done'] else ""
            emoji = "🔄" if task.get('from_template', False) else "📌"
            time_emoji = f"⏱️{task.get('time_estimate', 0)}min " if task.get('time_estimate') else ""
            st.markdown(f"<span style='{task_style}'>{emoji} {time_emoji}{task['task']}</span>", unsafe_allow_html=True)
        
        with col3:
            # NEW FEATURE: Quick edit
            if can_edit and st.button("✏️", key=f"edit-{date_str}-{routine_name}-{task_index}", help="Quick edit"):
                st.session_state[f"editing_{date_str}_{routine_name}_{task_index}"] = True
        
        with col4:
            # Delete button (only for non-template tasks or general tasks)
            if can_edit and (not task.get('from_template', False) or routine_name == "General Tasks"):
                if st.button("🗑️", key=f"delete-{date_str}-{routine_name}-{task_index}", help="Delete task"):
                    tasks = self._get_routine_tasks_for_day(date_str, routine_name)
                    tasks.pop(task_index)
                    self.data_manager.save_data(st.session_state.data)
                    st.rerun()

        # NEW FEATURE: Quick edit inline
        if st.session_state.get(f"editing_{date_str}_{routine_name}_{task_index}"):
            with st.form(key=f"quick_edit_{date_str}_{routine_name}_{task_index}"):
                new_name = st.text_input("Edit task:", value=task['task'])
                new_time = st.number_input("Time (min):", value=task.get('time_estimate', 15))
                col1, col2 = st.columns(2)
                with col1:
                    if st.form_submit_button("💾 Save"):
                        task['task'] = new_name
                        task['time_estimate'] = new_time
                        del st.session_state[f"editing_{date_str}_{routine_name}_{task_index}"]
                        self.data_manager.save_data(st.session_state.data)
                        st.rerun()
                with col2:
                    if st.form_submit_button("❌ Cancel"):
                        del st.session_state[f"editing_{date_str}_{routine_name}_{task_index}"]
                        st.rerun()

    def _render_overall_calendar(self):
        """Render calendar showing overall progress across all routines"""
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if st.button("⬅️ Prev Month", key="overall_prev", use_container_width=True):
                self._navigate_month(-1)
        with col2:
            st.subheader(f"Overall - {st.session_state.current_month.strftime('%B %Y')}")
        with col3:
            if st.button("Next Month ➡️", key="overall_next", use_container_width=True):
                self._navigate_month(1)

        # Calendar grid for overall progress
        month_cal = calendar.monthcalendar(st.session_state.current_month.year, st.session_state.current_month.month)
        
        # Day headers
        cols = st.columns(7)
        for i, day in enumerate(WEEKDAYS):
            with cols[i]:
                st.markdown(f"**{day}**")

        # Calendar days with overall progress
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
                        
                        all_tasks = self._get_all_tasks_for_day(day_date.strftime("%Y-%m-%d"))
                        completed = len([task for task in all_tasks if task['done']])
                        total = len(all_tasks)
                        
                        is_selected = day_date == st.session_state.selected_date
                        is_today = day_date == datetime.now().date()
                        is_future = day_date > datetime.now().date()
                        
                        button_type = "primary" if is_selected else "secondary"
                        button_label = f"**{day_num}**" if is_today else str(day_num)
                        
                        if st.button(button_label, key=f"overall-cal-{day_date}", 
                                   use_container_width=True, type=button_type,
                                   disabled=is_future):
                            st.session_state.selected_date = day_date
                            st.rerun()

                        # Overall progress indicator
                        if total > 0:
                            progress = completed / total
                            if progress == 1:
                                color = "🟢"  # All completed
                                st.caption(f"{color} {completed}/{total}")
                            elif progress > 0.5:
                                color = "🟡"  # More than half
                                st.caption(f"{color} {completed}/{total}")
                            elif progress > 0:
                                color = "🟠"  # Some completed
                                st.caption(f"{color} {completed}/{total}")
                            else:
                                color = "🔴"  # None completed
                                st.caption(f"{color} {completed}/{total}")

    def _render_routine_calendar(self, routine_name):
        """Render calendar for a specific routine"""
        col1, col2 = st.columns([2, 1])
        with col1:
            st.write(f"**{routine_name} Progress**")
        
        # Calendar grid for routine progress
        month_cal = calendar.monthcalendar(st.session_state.current_month.year, st.session_state.current_month.month)
        
        # Day headers
        cols = st.columns(7)
        for i, day in enumerate(WEEKDAYS):
            with cols[i]:
                st.markdown(f"**{day}**")

        # Calendar days with routine progress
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
                        
                        routine_tasks = self._get_routine_tasks_for_day(day_date.strftime("%Y-%m-%d"), routine_name)
                        completed = len([task for task in routine_tasks if task['done']])
                        total = len(routine_tasks)
                        
                        is_selected = day_date == st.session_state.selected_date
                        
                        button_label = str(day_num)
                        
                        if st.button(button_label, key=f"{routine_name}-cal-{day_date}", 
                                   use_container_width=True, type="secondary"):
                            st.session_state.selected_date = day_date
                            st.rerun()

                        # Routine progress indicator
                        if total > 0:
                            progress = completed / total
                            if progress == 1:
                                color = "🟢"
                            elif progress > 0.5:
                                color = "🟡"
                            elif progress > 0:
                                color = "🟠"
                            else:
                                color = "🔴"
                            
                            st.caption(f"{color} {completed}/{total}")

    def _navigate_month(self, direction):
        current = st.session_state.current_month
        if direction == -1:
            st.session_state.current_month = (current.replace(day=1) - timedelta(days=1)).replace(day=1)
        else:
            st.session_state.current_month = (current.replace(day=28) + timedelta(days=4)).replace(day=1)
        st.rerun()

    def _render_routines_management(self):
        st.title("🛠️ Manage Routines")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("Your Routines")
        
        with col2:
            if st.button("➕ Create New Routine", use_container_width=True):
                st.session_state.show_routine_editor = True
                st.session_state.editing_routine = "new"
                st.session_state.new_routine_name = ""
                st.session_state.new_task_text = ""
                st.rerun()
        
        # Display existing routines
        routines = st.session_state.data['routines']
        for routine_name, tasks in routines.items():
            with st.expander(f"{routine_name} ({len(tasks)} tasks)", expanded=True):
                col1, col2, col3 = st.columns([3, 1, 1])
                
                with col1:
                    st.write("**Tasks:**")
                    for i, task in enumerate(tasks):
                        time_info = f" - ⏱️{task.get('time_estimate', 0)}min" if task.get('time_estimate') else ""
                        st.write(f"• {task['task']}{time_info}")
                
                with col2:
                    if st.button("✏️ Edit", key=f"edit_{routine_name}", use_container_width=True):
                        st.session_state.show_routine_editor = True
                        st.session_state.editing_routine = routine_name
                        st.session_state.new_routine_name = routine_name
                        st.rerun()
                
                with col3:
                    if st.button("🗑️ Delete", key=f"delete_{routine_name}", use_container_width=True):
                        if len(routines) > 1:  # Prevent deleting all routines
                            del routines[routine_name]
                            self.data_manager.save_data(st.session_state.data)
                            st.success(f"Deleted {routine_name}")
                            st.rerun()
                        else:
                            st.error("You must have at least one routine")
        
        # Routine editor (using columns instead of dialog)
        if st.session_state.show_routine_editor:
            self._render_routine_editor()

    def _render_routine_editor(self):
        """Render routine creation/editing interface"""
        st.markdown("---")
        st.subheader("✏️ Routine Editor")
        
        is_new = st.session_state.editing_routine == "new"
        
        if is_new:
            st.write("Create a new routine")
            routine_name = st.text_input("Routine Name:", value=st.session_state.new_routine_name,
                                       placeholder="e.g., 🌅 Morning Routine")
            current_tasks = []
        else:
            st.write(f"Editing {st.session_state.editing_routine}")
            routine_name = st.text_input("Routine Name:", value=st.session_state.new_routine_name)
            current_tasks = st.session_state.data['routines'][st.session_state.editing_routine].copy()
        
        st.subheader("Tasks in this routine")
        
        # Display current tasks
        updated_tasks = []
        for i, task in enumerate(current_tasks):
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                new_task_name = st.text_input(f"Task {i+1}", value=task['task'], 
                                            key=f"task_{i}", label_visibility="collapsed")
            with col2:
                new_time = st.number_input("Min", value=task.get('time_estimate', 15), 
                                         key=f"time_{i}", min_value=1, max_value=120,
                                         label_visibility="collapsed")
            with col3:
                if st.button("🗑️", key=f"del_task_{i}"):
                    # Remove this task - will be handled in the next iteration
                    continue
            updated_tasks.append({"task": new_task_name, "done": False, "time_estimate": new_time})
        
        current_tasks = updated_tasks
        
        # Add new task
        col1, col2, col3 = st.columns([3, 1, 1])
        with col1:
            new_task = st.text_input("Add new task:", placeholder="Enter task description...", 
                                   key="new_routine_task", value=st.session_state.new_task_text)
        with col2:
            new_time = st.number_input("Time", min_value=1, max_value=120, value=15,
                                     key="new_task_time", label_visibility="collapsed")
        with col3:
            if st.button("➕ Add", use_container_width=True) and new_task:
                current_tasks.append({"task": new_task, "done": False, "time_estimate": new_time})
                st.session_state.new_task_text = ""
                st.rerun()
        
        # Save/Cancel buttons
        col1, col2, col3 = st.columns([1, 1, 1])
        with col1:
            if st.button("💾 Save Routine", use_container_width=True) and routine_name:
                if is_new:
                    # Create new routine
                    st.session_state.data['routines'][routine_name] = current_tasks
                    st.success(f"Created new routine: {routine_name}")
                else:
                    # Update existing routine
                    if routine_name != st.session_state.editing_routine:
                        # Name changed, create new and delete old
                        st.session_state.data['routines'][routine_name] = current_tasks
                        del st.session_state.data['routines'][st.session_state.editing_routine]
                        st.success(f"Updated routine: {routine_name}")
                    else:
                        # Just update tasks
                        st.session_state.data['routines'][routine_name] = current_tasks
                        st.success(f"Updated routine: {routine_name}")
                
                self.data_manager.save_data(st.session_state.data)
                st.session_state.show_routine_editor = False
                st.session_state.editing_routine = None
                st.rerun()
        
        with col2:
            if st.button("❌ Cancel", use_container_width=True):
                st.session_state.show_routine_editor = False
                st.session_state.editing_routine = None
                st.rerun()
        
        with col3:
            if not is_new and st.button("🗑️ Delete Routine", use_container_width=True, type="secondary"):
                if len(st.session_state.data['routines']) > 1:
                    del st.session_state.data['routines'][st.session_state.editing_routine]
                    self.data_manager.save_data(st.session_state.data)
                    st.session_state.show_routine_editor = False
                    st.session_state.editing_routine = None
                    st.success(f"Deleted routine: {st.session_state.editing_routine}")
                    st.rerun()
                else:
                    st.error("You must have at least one routine")

    def _render_analytics(self):
        st.title("📈 Advanced Analytics")
        
        stats = st.session_state.data['stats']
        
        # NEW FEATURE: Key metrics dashboard
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Tasks Completed", stats.get('total_tasks_completed', 0))
        with col2:
            st.metric("Current Streak", f"{stats.get('current_streak', 0)} days")
        with col3:
            st.metric("Longest Streak", f"{stats.get('longest_streak', 0)} days")
        with col4:
            time_saved = stats.get('total_time_saved', 0)
            hours_saved = time_saved // 60
            minutes_saved = time_saved % 60
            st.metric("Time Saved", f"{hours_saved}h {minutes_saved}m")
        
        # NEW FEATURE: Weekly completion chart
        st.subheader("📊 Weekly Performance")
        
        dates = []
        overall_rates = []
        routine_data = {}
        
        # Initialize routine data structure
        for routine_name in st.session_state.data['routines']:
            routine_data[routine_name] = []
        
        for i in range(6, -1, -1):  # Last 7 days
            date = datetime.now().date() - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d")
            dates.append(date.strftime('%a %m/%d'))
            
            # Overall completion
            all_tasks = self._get_all_tasks_for_day(date_str)
            total_all = len(all_tasks)
            completed_all = len([task for task in all_tasks if task['done']])
            overall_rate = (completed_all / total_all * 100) if total_all > 0 else 0
            overall_rates.append(overall_rate)
            
            # Routine-wise completion
            for routine_name in st.session_state.data['routines']:
                routine_tasks = self._get_routine_tasks_for_day(date_str, routine_name)
                total_routine = len(routine_tasks)
                completed_routine = len([task for task in routine_tasks if task['done']])
                routine_rate = (completed_routine / total_routine * 100) if total_routine > 0 else 0
                routine_data[routine_name].append(routine_rate)
        
        # Create chart data
        chart_data = pd.DataFrame({'Date': dates, 'Overall': overall_rates})
        for routine_name, rates in routine_data.items():
            chart_data[routine_name] = rates
        
        fig = px.line(chart_data, x='Date', y=chart_data.columns[1:], 
                     title="Daily Completion Rates",
                     markers=True)
        fig.update_layout(yaxis_range=[0, 100])
        st.plotly_chart(fig, use_container_width=True)
        
        # NEW FEATURE: Routine performance summary
        st.subheader("🏆 Routine Performance (Last 30 Days)")
        routines = st.session_state.data['routines']
        
        for routine_name in routines:
            col1, col2, col3, col4 = st.columns([2, 1, 1, 2])
            with col1:
                st.write(f"**{routine_name}**")
            with col2:
                # Calculate average completion for this routine
                total_days = 0
                completed_days = 0
                total_time = 0
                
                for i in range(30):  # Last 30 days
                    date = datetime.now().date() - timedelta(days=i)
                    date_str = date.strftime("%Y-%m-%d")
                    routine_tasks = self._get_routine_tasks_for_day(date_str, routine_name)
                    total = len(routine_tasks)
                    completed = len([task for task in routine_tasks if task['done']])
                    if total > 0 and completed == total:
                        completed_days += 1
                    if total > 0:
                        total_days += 1
                    
                    # Calculate time for completed tasks
                    for task in routine_tasks:
                        if task['done']:
                            total_time += task.get('time_estimate', 0)
                
                completion_rate = (completed_days / total_days * 100) if total_days > 0 else 0
                st.metric("Perfect Days", f"{int(completion_rate)}%")
            with col3:
                st.progress(completion_rate/100)
            with col4:
                hours = total_time // 60
                minutes = total_time % 60
                st.caption(f"⏱️ {hours}h {minutes}m invested")
        
        # NEW FEATURE: Best performing day of week
        st.subheader("📅 Weekly Patterns")
        day_performance = {day: [] for day in WEEKDAYS}
        
        for i in range(90):  # Last 90 days
            date = datetime.now().date() - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d")
            day_name = date.strftime('%a')
            
            all_tasks = self._get_all_tasks_for_day(date_str)
            total = len(all_tasks)
            completed = len([task for task in all_tasks if task['done']])
            if total > 0:
                completion_rate = (completed / total * 100)
                day_performance[day_name].append(completion_rate)
        
        # Calculate averages
        avg_performance = {}
        for day, rates in day_performance.items():
            if rates:
                avg_performance[day] = sum(rates) / len(rates)
        
        if avg_performance:
            best_day = max(avg_performance, key=avg_performance.get)
            worst_day = min(avg_performance, key=avg_performance.get)
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Most Productive Day", f"{best_day} ({int(avg_performance[best_day])}%)")
            with col2:
                st.metric("Least Productive Day", f"{worst_day} ({int(avg_performance[worst_day])}%)")
            
            # Display as bar chart
            performance_df = pd.DataFrame({
                'Day': list(avg_performance.keys()),
                'Completion Rate': list(avg_performance.values())
            })
            fig = px.bar(performance_df, x='Day', y='Completion Rate', 
                        title="Average Completion by Day of Week")
            st.plotly_chart(fig, use_container_width=True)

    def _render_goals(self):
        """NEW FEATURE: Goal tracking"""
        st.title("🎯 Goals & Targets")
        
        goals = st.session_state.data['goals']
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.subheader("Daily Goal")
            daily_target = st.number_input("Daily completion %:", min_value=10, max_value=100, 
                                         value=goals.get('daily_target', 70))
            goals['daily_target'] = daily_target
            
            # Calculate today's progress
            today_str = datetime.now().strftime("%Y-%m-%d")
            all_tasks = self._get_all_tasks_for_day(today_str)
            completed = len([task for task in all_tasks if task['done']])
            total = len(all_tasks)
            today_percent = (completed / total * 100) if total > 0 else 0
            
            st.metric("Today's Progress", f"{int(today_percent)}%", 
                     delta=f"Target: {daily_target}%")
            st.progress(today_percent/100)
        
        with col2:
            st.subheader("Weekly Goal")
            weekly_target = st.number_input("Perfect days per week:", min_value=1, max_value=7,
                              value=min(goals.get('weekly_target', 5), 7))
            goals['weekly_target'] = weekly_target
            
            # Calculate this week's perfect days
            perfect_days = 0
            for i in range(7):
                date = datetime.now().date() - timedelta(days=i)
                date_str = date.strftime("%Y-%m-%d")
                all_tasks = self._get_all_tasks_for_day(date_str)
                if all_tasks:
                    completed = len([task for task in all_tasks if task['done']])
                    if completed == len(all_tasks):
                        perfect_days += 1
            
            st.metric("This Week", f"{perfect_days}/{weekly_target}")
            st.progress(perfect_days/weekly_target)
        
        with col3:
            st.subheader("Monthly Goal")
            monthly_target = st.number_input("Perfect days per month:", min_value=5, max_value=31,
                                           value=goals.get('monthly_target', 20))
            goals['monthly_target'] = monthly_target
            
            # Calculate this month's perfect days
            perfect_days_month = 0
            for i in range(30):
                date = datetime.now().date() - timedelta(days=i)
                date_str = date.strftime("%Y-%m-%d")
                all_tasks = self._get_all_tasks_for_day(date_str)
                if all_tasks:
                    completed = len([task for task in all_tasks if task['done']])
                    if completed == len(all_tasks):
                        perfect_days_month += 1
            
            st.metric("This Month", f"{perfect_days_month}/{monthly_target}")
            st.progress(perfect_days_month/monthly_target)
        
        self.data_manager.save_data(st.session_state.data)
        
        # NEW FEATURE: Goal recommendations
        st.subheader("💡 Goal Recommendations")
        
        if today_percent < daily_target:
            st.warning(f"Aim to complete {int((daily_target/100)*total) - completed} more tasks today to reach your daily goal!")
        
        if perfect_days < weekly_target:
            days_left = 7 - (datetime.now().weekday() + 1) % 7
            needed = weekly_target - perfect_days
            st.info(f"You need {needed} more perfect day(s) in the next {days_left} days to reach your weekly goal!")

    def _render_notes(self):
        """NEW FEATURE: Notes management"""
        st.title("📝 Notes & Journal")
        
        notes = st.session_state.data.get('notes', {})
        
        # Quick note for today
        st.subheader("Today's Note")
        today_str = datetime.now().strftime("%Y-%m-%d")
        current_note = notes.get(today_str, "")
        
        new_note = st.text_area("Write your note for today:", value=current_note,
                              placeholder="Reflect on your day, write ideas, or plan for tomorrow...",
                              height=150)
        
        if new_note != current_note:
            st.session_state.data.setdefault('notes', {})[today_str] = new_note
            self.data_manager.save_data(st.session_state.data)
            st.success("Note saved!")
        
        # Past notes
        st.subheader("Past Notes")
        if notes:
            # Sort notes by date (newest first)
            sorted_dates = sorted(notes.keys(), reverse=True)
            for date_str in sorted_dates[:10]:  # Show last 10 notes
                if date_str != today_str and notes[date_str].strip():
                    with st.expander(f"{date_str} - {notes[date_str][:50]}..."):
                        st.write(notes[date_str])
                        if st.button("Delete", key=f"del_note_{date_str}"):
                            del notes[date_str]
                            self.data_manager.save_data(st.session_state.data)
                            st.rerun()
        else:
            st.info("No past notes found. Start writing to see them here!")

    def _render_backup(self):
        """NEW FEATURE: Data backup and restore"""
        st.title("🔄 Backup & Restore")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Backup Data")
            st.info("Create a backup of your current data")
            
            if st.button("💾 Create Backup", use_container_width=True):
                backup_data = st.session_state.data.copy()
                backup_data['backup_date'] = datetime.now().isoformat()
                
                # Save to file
                backup_filename = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(backup_filename, 'w') as f:
                    json.dump(backup_data, f, indent=2)
                
                st.success(f"Backup created: {backup_filename}")
                st.download_button(
                    label="📥 Download Backup",
                    data=json.dumps(backup_data, indent=2),
                    file_name=backup_filename,
                    mime="application/json"
                )
        
        with col2:
            st.subheader("Restore Data")
            st.warning("This will replace your current data!")
            
            uploaded_file = st.file_uploader("Choose a backup file", type=['json'])
            if uploaded_file is not None:
                try:
                    backup_data = json.load(uploaded_file)
                    if st.button("🔄 Restore from Backup", type="secondary", use_container_width=True):
                        st.session_state.data = backup_data
                        self.data_manager.save_data(st.session_state.data)
                        st.success("Data restored successfully!")
                        st.rerun()
                except Exception as e:
                    st.error(f"Error reading backup file: {e}")
        
        # NEW FEATURE: Quick day copy
        st.subheader("📋 Copy Day")
        st.write("Copy tasks from one day to another")
        
        col1, col2, col3 = st.columns([2, 2, 1])
        with col1:
            source_date = st.date_input("Copy from:", value=datetime.now().date() - timedelta(days=1))
        with col2:
            target_date = st.date_input("Copy to:", value=datetime.now().date())
        with col3:
            if st.button("📋 Copy", use_container_width=True):
                source_str = source_date.strftime("%Y-%m-%d")
                target_str = target_date.strftime("%Y-%m-%d")
                
                if source_str in st.session_state.data['daily_tasks']:
                    st.session_state.data['daily_tasks'][target_str] = st.session_state.data['daily_tasks'][source_str].copy()
                    self.data_manager.save_data(st.session_state.data)
                    st.success(f"Copied tasks from {source_str} to {target_str}")
                else:
                    st.error("No data found for source date")

    def _render_main_content(self):
        if st.session_state.current_view == 'dashboard':
            self._render_dashboard()
        elif st.session_state.current_view == 'routines':
            self._render_routines_management()
        elif st.session_state.current_view == 'analytics':
            self._render_analytics()
        elif st.session_state.current_view == 'goals':
            self._render_goals()
        elif st.session_state.current_view == 'notes':
            self._render_notes()
        elif st.session_state.current_view == 'backup':
            self._render_backup()

if __name__ == "__main__":
    app = RoutineTracker()
    app.run()
