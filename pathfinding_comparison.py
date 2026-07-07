import pygame
import random
import sys
import os
from queue import Queue, PriorityQueue
from itertools import count
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER


# --- SETTINGS ---
PANEL_WIDTH = 350
GRID_SIZE = 1000
GRID_SPACING = 15
WIDTH = PANEL_WIDTH + GRID_SIZE + 100  # Single grid view
HEIGHT = GRID_SIZE + 100
ROWS = 100
COLS = 100
CELL_SIZE = GRID_SIZE // COLS


# COLORS
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
PATH_BLUE = (64, 224, 208)
YELLOW = (255, 255, 0)
GREY = (200, 200, 200)
DARK_GREY = (50, 50, 50)
LIGHT_GREY = (220, 220, 220)
BUTTON_COLOR = (70, 130, 180)
BUTTON_HOVER = (100, 160, 210)
ORANGE = (255, 165, 0)
SAND_COLOR = (244, 164, 96)
WATER_COLOR = (173, 216, 230)


pygame.init()
WIN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pathfinding Algorithm Comparison - Multi-Trial Analysis")
FONT = pygame.font.Font(None, 28)
SMALL_FONT = pygame.font.Font(None, 20)
TINY_FONT = pygame.font.Font(None, 16)


# --- GRID SETUP ---
class Node:
   def __init__(self, row, col):
       self.row = row
       self.col = col
       self.color = WHITE
       self.is_wall = False
       self.cost = 1
       self.g = float('inf')
       self.h = 0
       self.f = float('inf')
       self.parent = None


   def draw(self, win, offset_x, offset_y):
       x = offset_x + self.col * CELL_SIZE
       y = offset_y + self.row * CELL_SIZE
       pygame.draw.rect(win, self.color, (x, y, CELL_SIZE, CELL_SIZE))


   def set_wall(self):
       self.is_wall = True
       self.color = BLACK
       self.cost = float('inf')


   def reset(self):
       self.is_wall = False
       self.color = WHITE
       self.cost = 1
       self.g = float('inf')
       self.h = 0
       self.f = float('inf')
       self.parent = None


   def make_start(self):
       self.color = GREEN


   def make_end(self):
       self.color = RED


   def make_path(self):
       self.color = PATH_BLUE


   def make_open(self):
       self.color = YELLOW


   def make_closed(self):
       self.color = GREY


   def make_sand(self):
       self.color = SAND_COLOR
       self.cost = 3


   def make_water(self):
       self.color = WATER_COLOR
       self.cost = 5


   def __lt__(self, other):
       return False


def make_grid():
   return [[Node(i, j) for j in range(COLS)] for i in range(ROWS)]


def copy_grid(grid):
   new_grid = make_grid()
   for i in range(ROWS):
       for j in range(COLS):
           src = grid[i][j]
           if src.is_wall:
               new_grid[i][j].set_wall()
           else:
               if src.cost == 3:
                   new_grid[i][j].make_sand()
               elif src.cost == 5:
                   new_grid[i][j].make_water()
               else:
                  
                   new_grid[i][j].reset()
   return new_grid


def draw_grid(win, grid, offset_x, offset_y, label):
   for row in grid:
       for node in row:
           node.draw(win, offset_x, offset_y)
  
   for i in range(ROWS + 1):
       pygame.draw.line(win, DARK_GREY,
                       (offset_x, offset_y + i * CELL_SIZE),
                       (offset_x + GRID_SIZE, offset_y + i * CELL_SIZE))
   for j in range(COLS + 1):
       pygame.draw.line(win, DARK_GREY,
                       (offset_x + j * CELL_SIZE, offset_y),
                       (offset_x + j * CELL_SIZE, offset_y + GRID_SIZE))
  
   # Draw label with larger font at top
   label_surf = FONT.render(label, True, BLACK)
   label_bg = pygame.Rect(offset_x, offset_y - 40, GRID_SIZE, 35)
   pygame.draw.rect(win, LIGHT_GREY, label_bg)
   pygame.draw.rect(win, DARK_GREY, label_bg, 2)
   win.blit(label_surf, (offset_x + GRID_SIZE//2 - label_surf.get_width()//2, offset_y - 35))


# --- UI ELEMENTS ---
class Button:
   def __init__(self, x, y, width, height, text, color=BUTTON_COLOR):
       self.rect = pygame.Rect(x, y, width, height)
       self.text = text
       self.color = color
       self.hover_color = BUTTON_HOVER
       self.is_hovered = False
       self.active = False


   def draw(self, win):
       if self.active:
           color = ORANGE
       elif self.is_hovered:
           color = self.hover_color
       else:
           color = self.color
       pygame.draw.rect(win, color, self.rect, border_radius=5)
       pygame.draw.rect(win, BLACK, self.rect, 2, border_radius=5)
       text_surf = SMALL_FONT.render(self.text, True, WHITE)
       text_rect = text_surf.get_rect(center=self.rect.center)
       win.blit(text_surf, text_rect)


   def handle_event(self, event):
       if event.type == pygame.MOUSEMOTION:
           self.is_hovered = self.rect.collidepoint(event.pos)
       elif event.type == pygame.MOUSEBUTTONDOWN:
           if self.rect.collidepoint(event.pos):
               return True
       return False


class Slider:
   def __init__(self, x, y, width, height, min_val, max_val, initial_val, label):
       self.rect = pygame.Rect(x, y, width, height)
       self.min_val = min_val
       self.max_val = max_val
       self.value = initial_val
       self.label = label
       self.dragging = False
      
   def draw(self, win):
       text_surf = SMALL_FONT.render(self.label, True, BLACK)
       win.blit(text_surf, (self.rect.x, self.rect.y - 25))
       pygame.draw.rect(win, GREY, self.rect, border_radius=5)
       ratio = (self.value - self.min_val) / (self.max_val - self.min_val)
       handle_x = self.rect.x + int(ratio * self.rect.width)
       handle_rect = pygame.Rect(handle_x - 8, self.rect.y - 5, 16, self.rect.height + 10)
       pygame.draw.rect(win, BUTTON_COLOR, handle_rect, border_radius=3)
       if isinstance(self.value, int):
           value_text = f"{self.value}"
       else:
           value_text = f"{int(self.value * 100)}%"
       value_surf = SMALL_FONT.render(value_text, True, BLACK)
       win.blit(value_surf, (self.rect.x + self.rect.width + 10, self.rect.y))
  
   def handle_event(self, event):
       if event.type == pygame.MOUSEBUTTONDOWN:
           handle_x = self.rect.x + int((self.value - self.min_val) / (self.max_val - self.min_val) * self.rect.width)
           handle_rect = pygame.Rect(handle_x - 8, self.rect.y - 5, 16, self.rect.height + 10)
           if handle_rect.collidepoint(event.pos) or self.rect.collidepoint(event.pos):
               self.dragging = True
       elif event.type == pygame.MOUSEBUTTONUP:
           self.dragging = False
       elif event.type == pygame.MOUSEMOTION and self.dragging:
           rel_x = event.pos[0] - self.rect.x
           ratio = max(0, min(1, rel_x / self.rect.width))
           self.value = self.min_val + ratio * (self.max_val - self.min_val)


# --- MAZE GENERATION ---
def random_maze(grid, density=0.3, start=None, end=None):
   for row in grid:
       for node in row:
           node.reset()
           if random.random() < density:
               node.set_wall()
           else:
               r = random.random()
               if r < 0.08:
                   node.make_water()
               elif r < 0.25:
                   node.make_sand()
               else:
                   node.reset()
   if start:
       start.reset()
       start.make_start()
   if end:
       end.reset()
       end.make_end()
   for pos in [start, end]:
       if pos:
           safe_positions = [(pos.row, pos.col), (pos.row+1, pos.col), (pos.row, pos.col+1),
                           (pos.row+1, pos.col+1), (pos.row-1, pos.col), (pos.row, pos.col-1)]
           for r, c in safe_positions:
               if 0 <= r < ROWS and 0 <= c < COLS:
                   if grid[r][c] != start and grid[r][c] != end:
                       grid[r][c].reset()
   if start:
       grid[start.row][start.col].make_start()
   if end:
       grid[end.row][end.col].make_end()


def generate_random_positions():
   quadrants = [
       (0, ROWS//2, 0, COLS//2),
       (ROWS//2, ROWS, COLS//2, COLS),
       (0, ROWS//2, COLS//2, COLS),
       (ROWS//2, ROWS, 0, COLS//2),
   ]
   start_quad, end_quad = random.sample(quadrants, 2)
   start_row = random.randint(start_quad[0], start_quad[1] - 1)
   start_col = random.randint(start_quad[2], start_quad[3] - 1)
   end_row = random.randint(end_quad[0], end_quad[1] - 1)
   end_col = random.randint(end_quad[2], end_quad[3] - 1)
   return (start_row, start_col), (end_row, end_col)


# --- PATHFINDING ---
def reconstruct_path(node):
   path = []
   current = node
   while current is not None:
       path.append(current)
       current = current.parent
   path.reverse()
   total_cost = sum(n.cost for n in path if n.cost != float('inf'))
   return path, total_cost


def get_neighbors(grid, node):
   neighbors = []
   if node.row > 0:
       neighbors.append(grid[node.row - 1][node.col])
   if node.row < ROWS - 1:
       neighbors.append(grid[node.row + 1][node.col])
   if node.col > 0:
       neighbors.append(grid[node.row][node.col - 1])
   if node.col < COLS - 1:
       neighbors.append(grid[node.row][node.col + 1])
   return neighbors


def heuristic(a, b):
   return abs(a.row - b.row) + abs(a.col - b.col)


def bfs(grid, start, end):
   queue = Queue()
   queue.put(start)
   came_from = {}
   visited = {start}
   nodes_expanded = 0


   while not queue.empty():
       current = queue.get()
       nodes_expanded += 1


       if current == end:
           cur = end
           path_nodes = []
           while cur != start:
               path_nodes.append(cur)
               cur = came_from.get(cur)
               if cur is None:
                   break
           path_nodes.append(start)
           path_nodes.reverse()
          
           for node in path_nodes:
               if node != start and node != end:
                   node.make_path()
          
           total_cost = sum(n.cost for n in path_nodes if n.cost != float('inf'))
           return True, nodes_expanded, total_cost


       for neighbor in get_neighbors(grid, current):
           if neighbor not in visited and not neighbor.is_wall:
               visited.add(neighbor)
               came_from[neighbor] = current
               neighbor.make_open()
               queue.put(neighbor)


       if current != start:
           current.make_closed()


   return False, nodes_expanded, 0


def dfs(grid, start, end):
   stack = [start]
   came_from = {}
   visited = {start}
   nodes_expanded = 0


   while stack:
       current = stack.pop()
      
       if current not in came_from and current != start:
           continue
          
       nodes_expanded += 1


       if current == end:
           cur = end
           path_nodes = []
           while cur != start:
               path_nodes.append(cur)
               cur = came_from.get(cur)
               if cur is None:
                   break
           path_nodes.append(start)
           path_nodes.reverse()
          
           for node in path_nodes:
               if node != start and node != end:
                   node.make_path()
          
           total_cost = sum(n.cost for n in path_nodes if n.cost != float('inf'))
           return True, nodes_expanded, total_cost


       for neighbor in get_neighbors(grid, current):
           if neighbor not in visited and not neighbor.is_wall:
               visited.add(neighbor)
               came_from[neighbor] = current
               neighbor.make_open()
               stack.append(neighbor)


       if current != start:
           current.make_closed()


   return False, nodes_expanded, 0


def a_star(grid, start, goal):
   counter = count()
   open_list = PriorityQueue()
   open_set_hash = {start}
   closed_list = set()
   nodes_expanded = 0
  
   for row in grid:
       for node in row:
           node.g = float('inf')
           node.parent = None
  
   start.g = 0
   start.h = heuristic(start, goal)
   start.f = start.g + start.h
  
   open_list.put((start.f, next(counter), start))
  
   while not open_list.empty():
       current = open_list.get()[2]
      
       if current in closed_list:
           continue
      
       if current in open_set_hash:
           open_set_hash.remove(current)
      
       nodes_expanded += 1
      
       if current == goal:
           path, total_cost = reconstruct_path(current)
           for node in path:
               if node != goal and node != start:
                   node.make_path()
           return True, nodes_expanded, total_cost
      
       closed_list.add(current)
       if current != start and current != goal:
           current.make_closed()
      
       for neighbor in get_neighbors(grid, current):
           if neighbor in closed_list or neighbor.is_wall:
               continue
          
           tentative_g = current.g + neighbor.cost
          
           if neighbor not in open_set_hash:
               open_set_hash.add(neighbor)
               neighbor.parent = current
               neighbor.g = tentative_g
               neighbor.h = heuristic(neighbor, goal)
               neighbor.f = neighbor.g + neighbor.h
               open_list.put((neighbor.f, next(counter), neighbor))
               if neighbor != goal:
                   neighbor.make_open()
           elif tentative_g < neighbor.g:
               neighbor.parent = current
               neighbor.g = tentative_g
               neighbor.f = neighbor.g + neighbor.h
               open_list.put((neighbor.f, next(counter), neighbor))
  
   return False, nodes_expanded, 0


def gbfs(grid, start, end):
   counter = count()
   open_set = PriorityQueue()
   open_set_hash = {start}
   closed_set = set()
   nodes_expanded = 0
  
   for row in grid:
       for node in row:
           node.g = float('inf')
           node.parent = None
  
   start.g = 0
   priority = heuristic(start, end) + start.cost * 0.1
   open_set.put((priority, next(counter), start))


   while not open_set.empty():
       current = open_set.get()[2]
       if current in open_set_hash:
           open_set_hash.remove(current)
      
       nodes_expanded += 1
      
       if current == end:
           path, total_cost = reconstruct_path(current)
           for node in path:
               if node != end and node != start:
                   node.make_path()
           return True, nodes_expanded, total_cost
      
       closed_set.add(current)
       if current != start and current != end:
           current.make_closed()


       for neighbor in get_neighbors(grid, current):
           if neighbor in closed_set or neighbor.is_wall:
               continue
          
           tentative_g = current.g + neighbor.cost
          
           if neighbor not in open_set_hash or tentative_g < neighbor.g:
               open_set_hash.add(neighbor)
               neighbor.parent = current
               neighbor.g = tentative_g
               priority = heuristic(neighbor, end) + neighbor.cost * 0.1
               open_set.put((priority, next(counter), neighbor))
               if neighbor != end:
                   neighbor.make_open()


   return False, nodes_expanded, 0


# --- PDF GENERATION ---
def generate_pdf_report(all_trials_results, total_attempts, density, filename="pathfinding_report.pdf"):
   doc = SimpleDocTemplate(filename, pagesize=landscape(letter))
   elements = []
   styles = getSampleStyleSheet()
  
   title_style = ParagraphStyle(
       'CustomTitle',
       parent=styles['Heading1'],
       fontSize=24,
       textColor=colors.HexColor('#2C5F7F'),
       spaceAfter=30,
       alignment=TA_CENTER
   )
  
   heading_style = ParagraphStyle(
       'CustomHeading',
       parent=styles['Heading2'],
       fontSize=14,
       textColor=colors.HexColor('#2C5F7F'),
       spaceAfter=12,
       spaceBefore=12
   )
  
   title = Paragraph("Pathfinding Algorithm Multi-Trial Analysis Report", title_style)
   elements.append(title)
  
   timestamp = Paragraph(f"<para align=center><i>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i></para>", styles['Normal'])
   elements.append(timestamp)
  
   config_info = Paragraph(f"<para align=center><b>Wall Density: {int(density * 100)}% | Grid Size: {ROWS}×{COLS}</b></para>", styles['Normal'])
   elements.append(config_info)
  
   attempts_info = Paragraph(f"<para align=center><b>Successful Trials: {len(all_trials_results)} | Total Attempts: {total_attempts}</b></para>", styles['Normal'])
   elements.append(attempts_info)
   elements.append(Spacer(1, 0.2*inch))
  
   max_trials_to_show = min(1000, len(all_trials_results))
   elements.append(Paragraph(f"Sample of Successful Trials (showing first {max_trials_to_show} of {len(all_trials_results)})", heading_style))
  
   table_data = [['Trial', 'Algorithm', 'Status', 'Nodes Expanded', 'Path Cost', 'Efficiency']]
  
   for trial_num in range(1, max_trials_to_show + 1):
       results = all_trials_results[trial_num - 1]
       algo_names = ['BFS', 'DFS', 'A*', 'GBFS']
       algo_keys = ['bfs', 'dfs', 'astar', 'gbfs']
      
       for name, key in zip(algo_names, algo_keys):
           r = results[key]
           if r['found']:
               status = '✓'
               expanded = str(r['expanded'])
               path_cost = str(r['path_length'])
               efficiency = f"{r['path_length'] / r['expanded']:.4f}" if r['expanded'] > 0 else 'N/A'
           else:
               status = '✗'
               expanded = 'N/A'
               path_cost = 'N/A'
               efficiency = 'N/A'
          
           table_data.append([str(trial_num), name, status, expanded, path_cost, efficiency])
  
   table = Table(table_data, colWidths=[0.6*inch, 1*inch, 0.6*inch, 1.2*inch, 1*inch, 1*inch])
   table.setStyle(TableStyle([
       ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2C5F7F')),
       ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
       ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
       ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
       ('FONTSIZE', (0, 0), (-1, 0), 10),
       ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
       ('GRID', (0, 0), (-1, -1), 1, colors.black),
       ('FONTSIZE', (0, 1), (-1, -1), 8),
       ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
   ]))
  
   elements.append(table)
   elements.append(Spacer(1, 0.3*inch))
  
   algo_keys = ['bfs', 'dfs', 'astar', 'gbfs']
   algo_full_names = {
       'bfs': 'Breadth-First Search',
       'dfs': 'Depth-First Search',
       'astar': 'A-Star',
       'gbfs': 'Greedy Best-First Search'
   }
  
   averages = {}
   for key in algo_keys:
       expanded_list = [r[key]['expanded'] for r in all_trials_results if r[key]['found']]
       path_list = [r[key]['path_length'] for r in all_trials_results if r[key]['found']]
      
       success_count = sum(1 for r in all_trials_results if r[key]['found'])
       success_rate = (success_count / total_attempts * 100) if total_attempts > 0 else 0
      
       averages[key] = {
           'avg_expanded': sum(expanded_list) / len(expanded_list) if expanded_list else 0,
           'avg_path': sum(path_list) / len(path_list) if path_list else 0,
           'success_rate': success_rate,
           'trials_succeeded': len(expanded_list),
           'total_attempts': total_attempts
       }
  
   elements.append(Paragraph("Average Performance Across All Successful Trials", heading_style))
  
   avg_table_data = [['Algorithm', 'Success Rate', 'Trials Succeeded', 'Avg Nodes Expanded', 'Avg Path Cost', 'Avg Efficiency']]
  
   for key in algo_keys:
       avg = averages[key]
       if avg['trials_succeeded'] > 0:
           efficiency = f"{avg['avg_path'] / avg['avg_expanded']:.4f}"
       else:
           efficiency = 'N/A'
      
       avg_table_data.append([
           algo_full_names[key],
           f"{avg['success_rate']:.1f}%",
           f"{avg['trials_succeeded']}/{total_attempts}",
           f"{avg['avg_expanded']:.1f}" if avg['avg_expanded'] > 0 else 'N/A',
           f"{avg['avg_path']:.1f}" if avg['avg_path'] > 0 else 'N/A',
           efficiency
       ])
  
   avg_table = Table(avg_table_data, colWidths=[1.8*inch, 1*inch, 1.2*inch, 1.3*inch, 1.2*inch, 1*inch])
   avg_table.setStyle(TableStyle([
       ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4A7BA7')),
       ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
       ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
       ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
       ('FONTSIZE', (0, 0), (-1, 0), 10),
       ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
       ('BACKGROUND', (0, 1), (-1, -1), colors.lightblue),
       ('GRID', (0, 0), (-1, -1), 1, colors.black),
       ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
       ('FONTSIZE', (0, 1), (-1, -1), 9),
   ]))
  
   elements.append(avg_table)
   elements.append(Spacer(1, 0.3*inch))
  
   successful_algos = [k for k in algo_keys if averages[k]['trials_succeeded'] > 0]
  
   if successful_algos:
       best_expanded_key = min(successful_algos, key=lambda k: averages[k]['avg_expanded'])
       best_path_key = min(successful_algos, key=lambda k: averages[k]['avg_path'])
       best_success_key = max(successful_algos, key=lambda k: averages[k]['success_rate'])
      
       elements.append(Paragraph("Overall Best Performers", heading_style))
      
       summary_data = [
           ['Metric', 'Winner', 'Value'],
           ['Most Efficient (Fewest Nodes)',
            algo_full_names[best_expanded_key],
            f"{averages[best_expanded_key]['avg_expanded']:.1f} nodes"],
           ['Lowest Path Cost',
            algo_full_names[best_path_key],
            f"{averages[best_path_key]['avg_path']:.1f} cost"],
           ['Highest Success Rate',
            f"{algo_full_names[best_success_key]}",
            f"{averages[best_success_key]['success_rate']:.1f}%"]
       ]
      
       summary_table = Table(summary_data, colWidths=[2.5*inch, 2.5*inch, 2*inch])
       summary_table.setStyle(TableStyle([
           ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2C5F7F')),
           ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
           ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
           ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
           ('FONTSIZE', (0, 0), (-1, 0), 11),
           ('BACKGROUND', (0, 1), (-1, -1), colors.lightgreen),
           ('GRID', (0, 0), (-1, -1), 1, colors.black),
           ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
           ('FONTSIZE', (0, 1), (-1, -1), 10),
           ('TOPPADDING', (0, 1), (-1, -1), 8),
           ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
       ]))
      
       elements.append(summary_table)
   else:
       elements.append(Paragraph("<para><b>Result:</b> No algorithms found any paths in the successful trials.</para>", styles['Normal']))
  
   doc.build(elements)
   print(f"\n✓ PDF report generated: {filename}")
   return filename


# --- MAIN LOOP ---
def main():
   master_grid = make_grid()
  
   start_pos, end_pos = generate_random_positions()
   start = master_grid[start_pos[0]][start_pos[1]]
   end = master_grid[end_pos[0]][end_pos[1]]
   start.make_start()
   end.make_end()


   buttons = {
       'new_maze': Button(20, 50, 310, 40, "Generate Maze"),
       'clear': Button(20, 100, 310, 40, "Clear Walls/Terrain"),
       'run_single': Button(20, 170, 310, 50, "RUN SINGLE TRIAL"),
       'run_multi': Button(20, 230, 310, 50, "RUN MULTI-TRIAL"),
       'export_pdf': Button(20, 290, 310, 40, "Export to PDF"),
   }
  
   # Navigation buttons for single trial view
   nav_buttons = {
       'prev': Button(PANEL_WIDTH + 20, HEIGHT - 60, 150, 45, "◄ Previous"),
       'next': Button(PANEL_WIDTH + GRID_SIZE - 170, HEIGHT - 60, 150, 45, "Next ►"),
   }
  
   buttons['export_pdf'].color = GREY
  
   density_slider = Slider(20, 370, 240, 20, 0.0, 0.7, 0.3, "Wall Density:")
   trials_slider = Slider(20, 430, 240, 20, 1, 1000, 100, "Number of Trials:")


   single_trial_results = None
   current_algorithm_index = 0  # Track which algorithm to display
   all_trials_results = []
   total_attempts = 0
  
   clock = pygame.time.Clock()
   running = True
   running_trials = False
   current_trial = 0
   total_trials = 0


   while running:
       clock.tick(60)
      
       WIN.fill(LIGHT_GREY)
      
       title = FONT.render("Multi-Trial Algorithm Analysis", True, BLACK)
       WIN.blit(title, (20, 10))
      
       for button in buttons.values():
           button.draw(WIN)
      
       density_slider.draw(WIN)
       trials_slider.draw(WIN)
      
       instructions = [
           "Random start/end positions",
           "each time",
           "",
           "SINGLE: Run once, view grids",
           "MULTI: Run N trials, get stats",
           "",
           "Hold Shift: Water (cost 5)",
           "Hold Ctrl: Sand (cost 3)",
           "No modifier: Wall",
       ]
       y_offset = 490
       for line in instructions:
           text = TINY_FONT.render(line, True, DARK_GREY)
           WIN.blit(text, (20, y_offset))
           y_offset += 20
      
       if running_trials:
           progress_text = f"Successful: {current_trial}/{total_trials} | Attempts: {total_attempts}"
           progress_surf = SMALL_FONT.render(progress_text, True, ORANGE)
           WIN.blit(progress_surf, (20, 680))
          
           if total_attempts > 0:
               success_rate = (current_trial / total_attempts) * 100
               rate_text = f"Success Rate: {success_rate:.1f}%"
               rate_surf = TINY_FONT.render(rate_text, True, DARK_GREY)
               WIN.blit(rate_surf, (20, 705))
      
       if single_trial_results:
           # Display single algorithm at a time
           algo_keys = ['bfs', 'dfs', 'astar', 'gbfs']
           algo_names = ['BFS (Breadth-First Search)', 'DFS (Depth-First Search)',
                        'A* (Optimal Pathfinding)', 'Greedy Best-First Search']
          
           current_key = algo_keys[current_algorithm_index]
           current_name = algo_names[current_algorithm_index]
           current_data = single_trial_results[current_key]
          
           # Draw the grid centered
           grid_x = PANEL_WIDTH + 50
           grid_y = 50
           draw_grid(WIN, current_data['grid'], grid_x, grid_y, current_name)
          
           # Draw navigation buttons
           for nav_button in nav_buttons.values():
               nav_button.draw(WIN)
          
           # Display stats below the grid
           stats_y = grid_y + GRID_SIZE + 20
           if current_data['found']:
               stats_text = [
                   f"Path Found: YES",
                   f"Nodes Expanded: {current_data['expanded']}",
                   f"Path Cost: {current_data['path_length']}",
                   f"Efficiency: {current_data['path_length'] / current_data['expanded']:.4f}" if current_data['expanded'] > 0 else "Efficiency: N/A"
               ]
           else:
               stats_text = ["Path Found: NO"]
          
           for i, line in enumerate(stats_text):
               text_surf = SMALL_FONT.render(line, True, BLACK)
               WIN.blit(text_surf, (grid_x + 10, stats_y + i * 25))
          
           # Show algorithm indicator
           indicator_text = f"Algorithm {current_algorithm_index + 1} of 4"
           indicator_surf = TINY_FONT.render(indicator_text, True, DARK_GREY)
           WIN.blit(indicator_surf, (grid_x + GRID_SIZE//2 - indicator_surf.get_width()//2, HEIGHT - 35))
          
           buttons['export_pdf'].color = GREY
          
       elif all_trials_results:
           y_pos = 50
           summary_title = SMALL_FONT.render(f"MULTI-TRIAL RESULTS ({len(all_trials_results)} successful trials)", True, BLACK)
           WIN.blit(summary_title, (PANEL_WIDTH + 50, y_pos))
          
           config_text = TINY_FONT.render(f"Maze Density: {density_slider.value:.0%} | Grid: {ROWS}x{COLS}", True, DARK_GREY)
           WIN.blit(config_text, (PANEL_WIDTH + 50, y_pos + 25))
          
           attempts_text = TINY_FONT.render(f"Total Attempts: {total_attempts}", True, DARK_GREY)
           WIN.blit(attempts_text, (PANEL_WIDTH + 50, y_pos + 45))
           y_pos += 75
          
           algo_keys = ['bfs', 'dfs', 'astar', 'gbfs']
           algo_names = ['BFS', 'DFS', 'A*', 'GBFS']
          
           header = f"{'Algorithm':<15} {'Success':<12} {'Avg Expanded':<15} {'Avg Path Cost':<15}"
           header_surf = TINY_FONT.render(header, True, BLACK)
           WIN.blit(header_surf, (PANEL_WIDTH + 50, y_pos))
           y_pos += 25
          
           pygame.draw.line(WIN, BLACK, (PANEL_WIDTH + 50, y_pos), (PANEL_WIDTH + 650, y_pos), 2)
           y_pos += 10
          
           best_expanded = None
           best_path = None
           best_success = 0
          
           for name, key in zip(algo_names, algo_keys):
               expanded_list = [r[key]['expanded'] for r in all_trials_results if r[key]['found']]
               path_list = [r[key]['path_length'] for r in all_trials_results if r[key]['found']]
              
               success_count = sum(1 for r in all_trials_results if r[key]['found'])
               success_rate = (success_count / total_attempts * 100) if total_attempts > 0 else 0
              
               avg_expanded = sum(expanded_list) / len(expanded_list) if expanded_list else 0
               avg_path = sum(path_list) / len(path_list) if path_list else 0
              
               if expanded_list and (best_expanded is None or avg_expanded < best_expanded):
                   best_expanded = avg_expanded
               if path_list and (best_path is None or avg_path < best_path):
                   best_path = avg_path
               if success_rate > best_success:
                   best_success = success_rate
              
               expanded_str = f"{avg_expanded:.1f}" if expanded_list else "N/A"
               path_str = f"{avg_path:.1f}" if path_list else "N/A"
              
               row = f"{name:<15} {success_rate:>5.1f}%     {expanded_str:<15} {path_str:<15}"
               row_surf = TINY_FONT.render(row, True, DARK_GREY)
               WIN.blit(row_surf, (PANEL_WIDTH + 50, y_pos))
               y_pos += 22
          
           y_pos += 20
          
           best_title = SMALL_FONT.render("BEST PERFORMERS:", True, BLACK)
           WIN.blit(best_title, (PANEL_WIDTH + 50, y_pos))
           y_pos += 30
          
           for name, key in zip(algo_names, algo_keys):
               expanded_list = [r[key]['expanded'] for r in all_trials_results if r[key]['found']]
               path_list = [r[key]['path_length'] for r in all_trials_results if r[key]['found']]
               success_count = sum(1 for r in all_trials_results if r[key]['found'])
               success_rate = (success_count / total_attempts * 100) if total_attempts > 0 else 0
              
               avg_expanded = sum(expanded_list) / len(expanded_list) if expanded_list else float('inf')
               avg_path = sum(path_list) / len(path_list) if path_list else float('inf')
              
               awards = []
               if expanded_list and avg_expanded == best_expanded:
                   awards.append("★ Most Efficient")
               if path_list and avg_path == best_path:
                   awards.append("★ Lowest Cost")
               if success_rate == best_success and success_rate == 100:
                   awards.append("★ Perfect Success")
              
               if awards:
                   award_text = f"{name}: {', '.join(awards)}"
                   award_surf = TINY_FONT.render(award_text, True, GREEN)
                   WIN.blit(award_surf, (PANEL_WIDTH + 50, y_pos))
                   y_pos += 22
          
           buttons['export_pdf'].color = BUTTON_COLOR
          
       else:
           draw_grid(WIN, master_grid, PANEL_WIDTH + 50, 50, "Design Your Maze")
           buttons['export_pdf'].color = GREY


       pygame.display.update()


       for event in pygame.event.get():
           if event.type == pygame.QUIT:
               running = False


           # Handle navigation buttons
           if single_trial_results:
               if nav_buttons['prev'].handle_event(event):
                   current_algorithm_index = (current_algorithm_index - 1) % 4
               if nav_buttons['next'].handle_event(event):
                   current_algorithm_index = (current_algorithm_index + 1) % 4


           if buttons['new_maze'].handle_event(event):
               start_pos, end_pos = generate_random_positions()
               start = master_grid[start_pos[0]][start_pos[1]]
               end = master_grid[end_pos[0]][end_pos[1]]
              
               for row in master_grid:
                   for node in row:
                       if node != start and node != end:
                           node.reset()
               random_maze(master_grid, density=density_slider.value, start=start, end=end)
               single_trial_results = None
               all_trials_results = []
               current_algorithm_index = 0
          
           if buttons['clear'].handle_event(event):
               for row in master_grid:
                   for node in row:
                       if node != start and node != end:
                           node.reset()
               single_trial_results = None
               all_trials_results = []
               current_algorithm_index = 0
          
           if buttons['export_pdf'].handle_event(event):
               if all_trials_results:
                   try:
                       timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                       filename = f"pathfinding_multitrial_{timestamp}.pdf"
                       generate_pdf_report(all_trials_results, total_attempts, density_slider.value, filename)
                       print(f"\n{'='*60}")
                       print(f"✓ PDF REPORT GENERATED SUCCESSFULLY")
                       print(f"{'='*60}")
                       print(f"Filename: {filename}")
                       print(f"Location: {os.path.abspath(filename)}")
                       print(f"{'='*60}\n")
                      
                       import platform
                       import subprocess
                      
                       system = platform.system()
                       try:
                           if system == 'Darwin':
                               subprocess.run(['open', filename])
                           elif system == 'Windows':
                               os.startfile(filename)
                           elif system == 'Linux':
                               subprocess.run(['xdg-open', filename])
                           print("✓ PDF opened automatically")
                       except Exception as open_error:
                           print(f"Note: Could not auto-open PDF. Please open manually: {filename}")
                          
                   except Exception as e:
                       print(f"✗ Error generating PDF: {e}")
               else:
                   print("! No multi-trial results to export. Run multi-trial first.")
          
           if buttons['run_single'].handle_event(event):
               start_pos, end_pos = generate_random_positions()
              
               for row in master_grid:
                   for node in row:
                       node.reset()
              
               start = master_grid[start_pos[0]][start_pos[1]]
               end = master_grid[end_pos[0]][end_pos[1]]
               random_maze(master_grid, density=density_slider.value, start=start, end=end)
              
               grid_bfs = copy_grid(master_grid)
               grid_dfs = copy_grid(master_grid)
               grid_astar = copy_grid(master_grid)
               grid_gbfs = copy_grid(master_grid)
              
               start_bfs = grid_bfs[start.row][start.col]
               end_bfs = grid_bfs[end.row][end.col]
               start_dfs = grid_dfs[start.row][start.col]
               end_dfs = grid_dfs[end.row][end.col]
               start_astar = grid_astar[start.row][start.col]
               end_astar = grid_astar[end.row][end.col]
               start_gbfs = grid_gbfs[start.row][start.col]
               end_gbfs = grid_gbfs[end.row][end.col]
              
               start_bfs.make_start()
               end_bfs.make_end()
               start_dfs.make_start()
               end_dfs.make_end()
               start_astar.make_start()
               end_astar.make_end()
               start_gbfs.make_start()
               end_gbfs.make_end()
              
               print("\n" + "="*60)
               print("SINGLE TRIAL PATHFINDING")
               print("="*60)
              
               print("\nRunning BFS...")
               bfs_found, bfs_expanded, bfs_path = bfs(grid_bfs, start_bfs, end_bfs)
              
               print("Running DFS...")
               dfs_found, dfs_expanded, dfs_path = dfs(grid_dfs, start_dfs, end_dfs)
              
               print("Running A*...")
               astar_found, astar_expanded, astar_path = a_star(grid_astar, start_astar, end_astar)
              
               print("Running Greedy BFS...")
               gbfs_found, gbfs_expanded, gbfs_path = gbfs(grid_gbfs, start_gbfs, end_gbfs)
              
               single_trial_results = {
                   'bfs': {'grid': grid_bfs, 'found': bfs_found, 'expanded': bfs_expanded, 'path_length': bfs_path},
                   'dfs': {'grid': grid_dfs, 'found': dfs_found, 'expanded': dfs_expanded, 'path_length': dfs_path},
                   'astar': {'grid': grid_astar, 'found': astar_found, 'expanded': astar_expanded, 'path_length': astar_path},
                   'gbfs': {'grid': grid_gbfs, 'found': gbfs_found, 'expanded': gbfs_expanded, 'path_length': gbfs_path},
               }
               all_trials_results = []
               current_algorithm_index = 0  # Reset to first algorithm
              
               print("\n" + "="*60 + "\n")
          
           if buttons['run_multi'].handle_event(event):
               all_trials_results = []
               single_trial_results = None
               total_trials = int(trials_slider.value)
               current_trial = 0
               total_attempts = 0
               running_trials = True
               current_algorithm_index = 0
              
               selected_density = density_slider.value
              
               print("\n" + "="*60)
               print(f"MULTI-TRIAL ANALYSIS ({total_trials} trials)")
               print(f"Wall Density: {int(selected_density * 100)}%")
               print(f"Grid Size: {ROWS}×{COLS}")
               print("="*60)
              
               while current_trial < total_trials:
                   total_attempts += 1
                  
                   WIN.fill(LIGHT_GREY)
                   title = FONT.render("Multi-Trial Algorithm Analysis", True, BLACK)
                   WIN.blit(title, (20, 10))
                   for button in buttons.values():
                       button.draw(WIN)
                   density_slider.draw(WIN)
                   trials_slider.draw(WIN)
                   progress_text = f"Successful: {current_trial}/{total_trials} | Attempts: {total_attempts}"
                   progress_surf = FONT.render(progress_text, True, ORANGE)
                   WIN.blit(progress_surf, (PANEL_WIDTH + 200, HEIGHT // 2 - 20))
                   pygame.display.update()
                  
                   start_pos, end_pos = generate_random_positions()
                  
                   trial_grid = make_grid()
                   trial_start = trial_grid[start_pos[0]][start_pos[1]]
                   trial_end = trial_grid[end_pos[0]][end_pos[1]]
                   random_maze(trial_grid, density=selected_density, start=trial_start, end=trial_end)
                  
                   grid_bfs = copy_grid(trial_grid)
                   grid_dfs = copy_grid(trial_grid)
                   grid_astar = copy_grid(trial_grid)
                   grid_gbfs = copy_grid(trial_grid)
                  
                   start_bfs = grid_bfs[trial_start.row][trial_start.col]
                   end_bfs = grid_bfs[trial_end.row][trial_end.col]
                   start_dfs = grid_dfs[trial_start.row][trial_start.col]
                   end_dfs = grid_dfs[trial_end.row][trial_end.col]
                   start_astar = grid_astar[trial_start.row][trial_start.col]
                   end_astar = grid_astar[trial_end.row][trial_end.col]
                   start_gbfs = grid_gbfs[trial_start.row][trial_start.col]
                   end_gbfs = grid_gbfs[trial_end.row][trial_end.col]
                  
                   start_bfs.make_start()
                   end_bfs.make_end()
                   start_dfs.make_start()
                   end_dfs.make_end()
                   start_astar.make_start()
                   end_astar.make_end()
                   start_gbfs.make_start()
                   end_gbfs.make_end()
                  
                   bfs_found, bfs_expanded, bfs_path = bfs(grid_bfs, start_bfs, end_bfs)
                   dfs_found, dfs_expanded, dfs_path = dfs(grid_dfs, start_dfs, end_dfs)
                   astar_found, astar_expanded, astar_path = a_star(grid_astar, start_astar, end_astar)
                   gbfs_found, gbfs_expanded, gbfs_path = gbfs(grid_gbfs, start_gbfs, end_gbfs)
                  
                   trial_results = {
                       'bfs': {'found': bfs_found, 'expanded': bfs_expanded, 'path_length': bfs_path},
                       'dfs': {'found': dfs_found, 'expanded': dfs_expanded, 'path_length': dfs_path},
                       'astar': {'found': astar_found, 'expanded': astar_expanded, 'path_length': astar_path},
                       'gbfs': {'found': gbfs_found, 'expanded': gbfs_expanded, 'path_length': gbfs_path},
                   }
                  
                   if any(trial_results[key]['found'] for key in ['bfs', 'dfs', 'astar', 'gbfs']):
                       all_trials_results.append(trial_results)
                       current_trial += 1
                       print(f"Trial {current_trial}: SUCCESS (attempt #{total_attempts})")
                   else:
                       print(f"Attempt #{total_attempts}: FAILED (no path found, retrying...)")
              
               running_trials = False
              
               print("\n" + "="*60)
               print("MULTI-TRIAL SUMMARY")
               print("="*60)
               print(f"Successful Trials: {len(all_trials_results)}")
               print(f"Total Attempts: {total_attempts}")
               print(f"Success Rate: {len(all_trials_results) / total_attempts * 100:.1f}%")
               print(f"Density: {int(selected_density * 100)}%")
               print("="*60)
              
               algo_keys = ['bfs', 'dfs', 'astar', 'gbfs']
               algo_names = ['BFS', 'DFS', 'A*', 'GBFS']
              
               for name, key in zip(algo_names, algo_keys):
                   expanded_list = [r[key]['expanded'] for r in all_trials_results if r[key]['found']]
                   path_list = [r[key]['path_length'] for r in all_trials_results if r[key]['found']]
                   success_count = sum(1 for r in all_trials_results if r[key]['found'])
                   success_rate = (success_count / total_attempts * 100) if total_attempts > 0 else 0
                  
                   print(f"\n{name}:")
                   print(f"  Success Rate: {success_rate:.1f}% ({success_count}/{total_attempts})")
                   if expanded_list:
                       print(f"  Avg Nodes Expanded: {sum(expanded_list) / len(expanded_list):.1f}")
                       print(f"  Avg Path Cost: {sum(path_list) / len(path_list):.1f}")
                   else:
                       print(f"  No successful trials")
              
               print("\n" + "="*60 + "\n")
          
           density_slider.handle_event(event)
           trials_slider.handle_event(event)


           if not single_trial_results and not all_trials_results and not running_trials:
               if pygame.mouse.get_pressed()[0]:
                   pos = pygame.mouse.get_pos()
                   grid_x = PANEL_WIDTH + 50
                   grid_y = 50
                  
                   if (grid_x <= pos[0] < grid_x + GRID_SIZE and
                       grid_y <= pos[1] < grid_y + GRID_SIZE):
                       col = (pos[0] - grid_x) // CELL_SIZE
                       row = (pos[1] - grid_y) // CELL_SIZE
                       if 0 <= row < ROWS and 0 <= col < COLS:
                           node = master_grid[row][col]
                           if node != start and node != end:
                               keys = pygame.key.get_pressed()
                               if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
                                   node.make_water()
                               elif keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]:
                                   node.make_sand()
                               else:
                                   node.set_wall()


   pygame.quit()
   sys.exit()


if __name__ == "__main__":
   main()
