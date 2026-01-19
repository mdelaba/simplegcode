import pcbnew
import os
import subprocess
import sys
import wx

class SimpleGcodePlugin(pcbnew.ActionPlugin):
    def defaults(self):
        self.name = "Generate & Split G-Code"
        self.category = "Fabrication"
        self.description = "Run pcb2gcode and split files for tool changes"
        self.show_toolbar_button = True
        # Optional: Add an icon.png to the folder if you want an icon
        self.icon_file_name = os.path.join(os.path.dirname(__file__), 'icon.png')

    def Run(self):
        # 1. Get the current project path
        board = pcbnew.GetBoard()
        board_path = board.GetFileName()
        
        if not board_path:
            wx.MessageBox("Please save your board file first.", "Error", wx.OK | wx.ICON_ERROR)
            return

        project_dir = os.path.dirname(board_path)
        
        # Check for millproject file
        millproject_path = os.path.join(project_dir, "millproject")
        if not os.path.exists(millproject_path):
            wx.MessageBox(f"Error: 'millproject' file not found in:\n{project_dir}", "Missing Config", wx.OK | wx.ICON_ERROR)
            return

        # 2. Run pcb2gcode
        try:
            # We run pcb2gcode in the project directory so it picks up millproject automatically
            subprocess.check_call(["pcb2gcode"], cwd=project_dir)
        except subprocess.CalledProcessError as e:
            wx.MessageBox(f"pcb2gcode failed!\n\nError code: {e.returncode}", "Generation Error", wx.OK | wx.ICON_ERROR)
            return
        except FileNotFoundError:
            wx.MessageBox("Error: 'pcb2gcode' command not found.\nIs it installed?", "Missing Tool", wx.OK | wx.ICON_ERROR)
            return

        # 3. Run the separation script
        # We look for the script inside THIS plugin folder
        plugin_dir = os.path.dirname(__file__)
        script_path = os.path.join(plugin_dir, "gcode_tool_separation.py")
        
        if not os.path.exists(script_path):
             wx.MessageBox(f"Error: Could not find script at:\n{script_path}", "Plugin Error", wx.OK | wx.ICON_ERROR)
             return

        try:
            # Run: python3 gcode_tool_separation.py <project_dir>
            # We use 'python3' explicitly.
            subprocess.check_call(["python3", script_path, project_dir], cwd=project_dir)
            
            wx.MessageBox("Success!\nG-Code generated and split.", "Done", wx.OK | wx.ICON_INFORMATION)
            
        except subprocess.CalledProcessError as e:
            wx.MessageBox(f"Separation script failed!\n\nError code: {e.returncode}", "Split Error", wx.OK | wx.ICON_ERROR)

# Register the plugin
SimpleGcodePlugin().register()
