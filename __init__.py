import pcbnew
import os
import subprocess
import sys
import wx

class SimpleGcodePlugin(pcbnew.ActionPlugin):
    def defaults(self):
        self.name = "Generate & Split G-Code"
        self.category = "Fabrication"
        self.description = "Setup gcode folder, run pcb2gcode, and split files."
        self.show_toolbar_button = True
        self.icon_file_name = os.path.join(os.path.dirname(__file__), 'icon.png')

    def Run(self):
        # 1. Get Project Details
        board = pcbnew.GetBoard()
        board_path = board.GetFileName()
        
        if not board_path:
            wx.MessageBox("Please save your board file first.", "Error", wx.OK | wx.ICON_ERROR)
            return

        project_dir = os.path.dirname(board_path)
        project_name = os.path.splitext(os.path.basename(board_path))[0]
        gcode_dir = os.path.join(project_dir, "gcode")
        plugin_dir = os.path.dirname(__file__)

        # 2. Create 'gcode' directory if it doesn't exist
        if not os.path.exists(gcode_dir):
            try:
                os.makedirs(gcode_dir, exist_ok=True)
            except OSError:
                wx.MessageBox(f"Could not create directory:\n{gcode_dir}", "Error", wx.OK | wx.ICON_ERROR)
                return

        # 3. Create 'millproject' file if it doesn't exist
        millproject_path = os.path.join(project_dir, "millproject")
        
        if not os.path.exists(millproject_path):
            template_path = os.path.join(plugin_dir, "millproject_template")
            
            # Check if template exists
            if not os.path.exists(template_path):
                 wx.MessageBox(f"Error: Template file missing at:\n{template_path}", "Plugin Error", wx.OK | wx.ICON_ERROR)
                 return

            try:
                # Read template
                with open(template_path, "r") as t:
                    template_content = t.read()
                
                # Fill template with project name
                final_content = template_content.format(name=project_name)
                
                # Write to project dir
                with open(millproject_path, "w") as f:
                    f.write(final_content)
                    
                wx.MessageBox(f"Created default configuration:\n{millproject_path}", "Setup Complete", wx.OK | wx.ICON_INFORMATION)
            except Exception as e:
                wx.MessageBox(f"Could not create millproject file.\nError: {str(e)}", "Write Error", wx.OK | wx.ICON_ERROR)
                return

        # 4. Run pcb2gcode
        try:
            subprocess.check_call(["pcb2gcode"], cwd=project_dir)
        except subprocess.CalledProcessError as e:
            wx.MessageBox(f"pcb2gcode failed!\nCheck your Gerber filenames.\nError code: {e.returncode}", "Generation Error", wx.OK | wx.ICON_ERROR)
            return
        except FileNotFoundError:
            wx.MessageBox("Error: 'pcb2gcode' not found in PATH.", "Missing Tool", wx.OK | wx.ICON_ERROR)
            return

        # 5. Run the Separation Script
        script_path = os.path.join(plugin_dir, "gcode_tool_separation.py")
        
        if not os.path.exists(script_path):
             wx.MessageBox(f"Error: Script missing at:\n{script_path}", "Plugin Error", wx.OK | wx.ICON_ERROR)
             return

        try:
            # Pass 'gcode_dir' to the script so it only scans the output folder
            subprocess.check_call(["python3", script_path, gcode_dir], cwd=project_dir)
            wx.MessageBox("Success!\nFiles generated in 'gcode' folder and split.", "Process Complete", wx.OK | wx.ICON_INFORMATION)
            
        except subprocess.CalledProcessError as e:
            wx.MessageBox(f"Separation script failed!\nError code: {e.returncode}", "Split Error", wx.OK | wx.ICON_ERROR)

# Register the plugin
SimpleGcodePlugin().register()
