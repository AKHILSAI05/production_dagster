from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_SECTION

OUT = 'deliverables/Ecommerce_Analytics_Platform_Requirements_Revision.docx'
BLUE = '2E74B5'; DARK = '1F4D78'; PALE = 'E8EEF5'; LIGHT = 'F4F6F9'; INK = '1F2937'

def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), color); tcPr.append(shd)

def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc; tcPr = tc.get_or_add_tcPr(); tcMar = tcPr.first_child_found_in('w:tcMar')
    if tcMar is None:
        tcMar = OxmlElement('w:tcMar'); tcPr.append(tcMar)
    for m, v in [('top', top), ('start', start), ('bottom', bottom), ('end', end)]:
        node = tcMar.find(qn('w:' + m))
        if node is None: node = OxmlElement('w:' + m); tcMar.append(node)
        node.set(qn('w:w'), str(v)); node.set(qn('w:type'), 'dxa')

def set_table_geometry(table, widths):
    table.alignment = WD_TABLE_ALIGNMENT.LEFT; table.autofit = False
    tblPr = table._tbl.tblPr
    tblW = tblPr.first_child_found_in('w:tblW'); tblW.set(qn('w:w'), str(sum(widths))); tblW.set(qn('w:type'), 'dxa')
    ind = OxmlElement('w:tblInd'); ind.set(qn('w:w'), '120'); ind.set(qn('w:type'), 'dxa'); tblPr.append(ind)
    grid = table._tbl.tblGrid
    for col, width in zip(grid.gridCol_lst, widths):
        col.set(qn('w:w'), str(width))
    for row in table.rows:
        for i, cell in enumerate(row.cells):
            cell.width = Inches(widths[i]/1440); cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcW = cell._tc.get_or_add_tcPr().first_child_found_in('w:tcW'); tcW.set(qn('w:w'), str(widths[i])); tcW.set(qn('w:type'), 'dxa')
            set_cell_margins(cell)

def set_font(run, size=11, bold=False, color=INK, italic=False):
    run.font.name = 'Calibri'; run._element.rPr.rFonts.set(qn('w:ascii'), 'Calibri'); run._element.rPr.rFonts.set(qn('w:hAnsi'), 'Calibri')
    run.font.size = Pt(size); run.bold = bold; run.italic = italic; run.font.color.rgb = RGBColor.from_string(color)

def add_text(doc, text, style=None, bold_prefix=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    if bold_prefix and text.startswith(bold_prefix):
        set_font(p.add_run(bold_prefix), bold=True); set_font(p.add_run(text[len(bold_prefix):]))
    else: set_font(p.add_run(text))
    return p

def bullet(doc, text):
    p = doc.add_paragraph(style='List Bullet'); p.paragraph_format.space_after = Pt(4); p.paragraph_format.line_spacing = 1.167; set_font(p.add_run(text)); return p

def numbered(doc, text):
    p = doc.add_paragraph(style='List Number'); p.paragraph_format.space_after = Pt(4); p.paragraph_format.line_spacing = 1.167; set_font(p.add_run(text)); return p

def add_table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = 'Table Grid'
    if widths is None: widths = [9360//len(headers)] * len(headers); widths[-1] += 9360-sum(widths)
    for cell, value in zip(t.rows[0].cells, headers):
        shade(cell, PALE); p=cell.paragraphs[0]; p.paragraph_format.space_after=Pt(0); set_font(p.add_run(str(value)), 10, True, DARK)
    for row in rows:
        cells=t.add_row().cells
        for cell, value in zip(cells, row):
            p=cell.paragraphs[0]; p.paragraph_format.space_after=Pt(0); set_font(p.add_run(str(value)), 10)
    set_table_geometry(t, widths)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

def add_architecture(doc, stages):
    for i, stage in enumerate(stages):
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(2)
        r=p.add_run(stage); set_font(r, 11, True, DARK)
        if i < len(stages)-1:
            a=doc.add_paragraph(); a.alignment=WD_ALIGN_PARAGRAPH.CENTER; a.paragraph_format.space_after=Pt(2); set_font(a.add_run('↓'), 16, True, BLUE)

def setup(doc):
    sec=doc.sections[0]; sec.top_margin=Inches(1); sec.bottom_margin=Inches(1); sec.left_margin=Inches(1); sec.right_margin=Inches(1); sec.header_distance=Inches(.492); sec.footer_distance=Inches(.492)
    normal=doc.styles['Normal']; normal.font.name='Calibri'; normal._element.rPr.rFonts.set(qn('w:ascii'),'Calibri'); normal._element.rPr.rFonts.set(qn('w:hAnsi'),'Calibri'); normal.font.size=Pt(11); normal.font.color.rgb=RGBColor.from_string(INK); normal.paragraph_format.space_after=Pt(6); normal.paragraph_format.line_spacing=1.10
    for name,size,color,before,after in [('Heading 1',16,BLUE,16,8),('Heading 2',13,BLUE,12,6),('Heading 3',12,DARK,8,4)]:
        s=doc.styles[name]; s.font.name='Calibri'; s._element.rPr.rFonts.set(qn('w:ascii'),'Calibri'); s._element.rPr.rFonts.set(qn('w:hAnsi'),'Calibri'); s.font.size=Pt(size); s.font.bold=True; s.font.color.rgb=RGBColor.from_string(color); s.paragraph_format.space_before=Pt(before); s.paragraph_format.space_after=Pt(after); s.paragraph_format.keep_with_next=True
    footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT; set_font(footer.add_run('E-commerce Analytics Platform Requirements Revision'),9,False,'6B7280')

def h(doc, text, level=1): return doc.add_heading(text, level=level)

doc=Document(); setup(doc)
p=doc.add_paragraph(); p.paragraph_format.space_before=Pt(12); p.paragraph_format.space_after=Pt(4); set_font(p.add_run('REQUIREMENTS REVISION DOCUMENT'),12,True,BLUE)
p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(8); set_font(p.add_run('E-commerce Analytics Platform'),26,True,DARK)
p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(24); set_font(p.add_run('Using Snowflake, Snowflake Native dbt, and Streamlit'),15,False,'4B5563')
add_table(doc, ['Document version', 'Purpose'], [['Revision 1.0', 'Define revised technical requirements for an enterprise analytics platform using Snowflake as the warehouse, Snowflake Native dbt for transformation, and Streamlit for interactive business intelligence.']], [1800,7560])

h(doc,'1. Data Architecture Revision')
h(doc,'1.1 Current Architecture',2); add_text(doc,'The existing implementation uses an external dbt environment for creating Silver and Gold layers.'); add_architecture(doc,['Raw Dataset','Snowflake','External dbt','Silver Layer / Gold Layer','Streamlit Dashboard'])
h(doc,'1.2 Revised Architecture Requirement',2); add_text(doc,'Replace the external dbt implementation with Snowflake Native dbt Projects/Worksheets. All Silver and Gold transformation logic must be developed directly inside Snowflake using Snowflake-supported dbt functionality.')
h(doc,'1.3 Reason for Revision',2); add_text(doc,'Because dbt transformations execute using Snowflake warehouse compute, a separate dbt environment introduces unnecessary complexity. The revised approach provides:')
for x in ['Centralized transformation management','Reduced infrastructure dependency','Better security management','Direct utilization of Snowflake compute resources','Easier deployment and maintenance','Improved governance']: bullet(doc,x)
h(doc,'1.4 Final Architecture',2); add_architecture(doc,['Raw Dataset','Snowflake Database','Bronze Layer','Snowflake Native dbt','Silver Layer','Gold Layer','Streamlit Dashboard'])

h(doc,'2. Bronze Layer Requirement')
h(doc,'Objective',2); add_text(doc,'The Bronze layer is the raw data preservation layer. It stores the original dataset exactly as received, without modification.')
h(doc,'Required Changes',2); add_text(doc,'Create a Bronze table in Snowflake. Example: BRONZE_RAW_SALES.',bold_prefix='Create')
h(doc,'Bronze Layer Rules',2); add_text(doc,'The following operations are not allowed:')
for x in ['Removing records','Updating original values','Applying business logic','Data cleaning','Data transformation']: bullet(doc,x)
h(doc,'Example',2); add_table(doc,['Field','Original Dataset','Bronze Layer'],[['Rating','Excellent','Excellent'],['Age','-5','-5'],['Discount','120','120']],[1800,3780,3780])
h(doc,'Purpose',2); add_text(doc,'The Bronze layer provides:'); [bullet(doc,x) for x in ['Data lineage','Historical preservation','Audit capability','Data recovery']]

h(doc,'3. Silver Layer Requirement')
h(doc,'Objective',2); add_text(doc,'The Silver layer contains cleaned, validated, standardized, and transformed data. All Silver transformations must be developed using Snowflake Native dbt Models.')
h(doc,'3.1 Character to Integer Conversion Requirement',2); h(doc,'Objective',3); add_text(doc,'Convert character-based numerical values into proper numerical formats.')
h(doc,'Required Changes',3); add_text(doc,'Columns that have numerical meaning but are stored as text must be converted.')
add_table(doc,['Example','Before','After'],[['Rating conversion','Excellent; Good; Average; Poor','5; 4; 3; 2'],['Rank conversion','Rank 1; Rank 2; Rank 3','1; 2; 3']],[2200,3580,3580])
h(doc,'Applicable Fields',3); [bullet(doc,x) for x in ['Rating','Rank','Score','Ordinal categories']]
h(doc,'Expected Outcome',3); add_text(doc,'Converted numerical values must support calculations, sorting, filtering, aggregation, and visualization.')
h(doc,'3.2 Decimal Standardization Requirement',2); h(doc,'Objective',3); add_text(doc,'Standardize decimal precision across analytical and financial columns.')
h(doc,'Required Changes',3); add_text(doc,'All decimal values should be rounded consistently. Example: 245.678934 becomes 245.68.')
h(doc,'Applicable Fields',3); [bullet(doc,x) for x in ['Sales amount','Cost','Profit','Profit margin','Product price','Average rating']]
h(doc,'3.3 Rating Validation Requirement',2); h(doc,'Objective',3); add_text(doc,'Ensure all rating values follow valid business rules.'); h(doc,'Validation Rule',3); add_text(doc,'0 ≤ Rating ≤ 5'); h(doc,'Invalid Examples',3); add_text(doc,'-1, 6, and 10.'); h(doc,'Implementation Requirement',3); add_text(doc,'Invalid records must not be permanently deleted. Create analytical validation views, for example SILVER_VALID_RATING_VIEW.')
h(doc,'3.4 Age Validation Requirement',2); h(doc,'Objective',3); add_text(doc,'Ensure customer age values are logically valid.'); h(doc,'Validation Rule',3); add_text(doc,'Age > 0'); h(doc,'Invalid Values',3); add_text(doc,'-5 and 0.'); h(doc,'Implementation',3); add_text(doc,'Exclude invalid values from analytical datasets but preserve them in Bronze.')
h(doc,'3.5 Discount Validation Requirement',2); h(doc,'Objective',3); add_text(doc,'Maintain realistic discount values.'); h(doc,'Validation Rule',3); add_text(doc,'0 ≤ Discount < 100'); h(doc,'Invalid Values',3); add_text(doc,'-10, 100, and 150.'); h(doc,'Reason',3); add_text(doc,'A 100% discount means the product is free and generally indicates incorrect data.')

h(doc,'4. Data Preservation Requirement')
h(doc,'Objective',2); add_text(doc,'Avoid permanent deletion of data during cleaning.'); h(doc,'Required Change',2); add_text(doc,'Instead of deleting invalid records, create cleaned analytical views.'); add_architecture(doc,['BRONZE_RAW_SALES','SILVER_VALID_SALES_VIEW']); h(doc,'Benefits',2); [bullet(doc,x) for x in ['Original data remains available','Cleaning rules can be modified later','Better auditability','Improved transparency']]

h(doc,'5. Date Range Filtering Requirement')
h(doc,'Objective',2); add_text(doc,'Provide interactive time-based analysis in Streamlit.')
h(doc,'5.1 Data Requirement',2); add_text(doc,'Convert the date column into proper DATE format. Example: order_date DATE.')
h(doc,'5.2 Predefined Date Filters',2); add_table(doc,['Filter','Logic'],[['Last 30 Days','Latest available date minus 30 days'],['Last 60 Days','Latest available date minus 60 days'],['Last 6 Months','Latest available date minus 6 months'],['Custom Date Range','Users select a start date and end date through a calendar interface']],[2600,6760])
h(doc,'5.3 Date Filter Impact',2); add_text(doc,'The selected date range must dynamically update:'); [bullet(doc,x) for x in ['Revenue','Profit','Loss','Sales trend','Product performance','Category performance']]

h(doc,'6. Gold Layer Requirement')
h(doc,'Objective',2); add_text(doc,'The Gold layer must be optimized for analytical queries and dashboard consumption. Separate the existing large table into multiple relational tables following Star Schema and Snowflake Schema principles.')
h(doc,'6.1 Fact Table Requirement',2); h(doc,'fact_sales',3); add_text(doc,'The fact table contains measurable business transactions. Required columns:'); [bullet(doc,x) for x in ['Order_ID','Customer_ID','Product_ID','Date_ID','Rating_ID','Quantity','Sales_Amount','Cost','Profit','Discount']]
h(doc,'6.2 Dimension Table Requirement',2)
for title, cols, rows, widths in [
('dim_country',['Country_ID','Country_Name'],[['101','USA'],['102','India'],['103','UK']],[2500,6860]),
('dim_city',['City_ID','City_Name','Country_ID'],[['1001','New York','101'],['1002','Delhi','102']],[2200,4960,2200])]:
    h(doc,title,3); add_table(doc,cols,rows,widths)
add_text(doc,'Relationship: One Country to Many Cities.')
for name, fields in [('dim_product',['Product_ID','Product_Name','Category_ID']),('dim_category',['Category_ID','Category_Name']),('dim_rating',['Rating_ID','Rating_Name','Rating_Value']),('dim_customer',['Customer_ID','Age','Gender','City_ID']),('dim_date',['Date_ID','Date','Month','Quarter','Year'])]:
    h(doc,name,3); add_text(doc,'Structure: ' + ', '.join(fields))

h(doc,'7. Universal Value Normalization Requirement')
h(doc,'Objective',2); add_text(doc,'Repeated universal values must be separated into reference tables.'); h(doc,'Universal Values Include',2); [bullet(doc,x) for x in ['Country','City','Category','Product Type','Rating','Customer Segment','Payment Type']]
h(doc,'Requirement',2); add_text(doc,'Every universal value must contain:'); [numbered(doc,x) for x in ['A unique numerical ID','A reference table','A primary key','A foreign key relationship']]
h(doc,'Example',2); add_table(doc,['Repeated values (do not store directly)','Normalized value'],[['USA; USA; USA','Country_ID 101'],['India; India','Country_ID 102']],[5200,4160])

h(doc,'8. Country-City Relationship Requirement')
h(doc,'Objective',2); add_text(doc,'Create a geographical hierarchy.'); h(doc,'Required Change',2); add_text(doc,'Assign Country a unique numerical identifier. Assign City a unique numerical identifier linked with Country_ID.')
add_table(doc,['Country_ID','Country_Name'],[['101','USA'],['102','India']],[2800,6560]); add_table(doc,['City_ID','City_Name','Country_ID'],[['1001','New York','101'],['1002','Delhi','102']],[2200,4960,2200])

h(doc,'9. Streamlit Dashboard Requirement')
h(doc,'Objective',2); add_text(doc,'Create an interactive business intelligence dashboard.')
h(doc,'9.1 Required Filters',2); [bullet(doc,x) for x in ['Country','City','Category','Product','Rating','Customer Segment','Date Range']]
h(doc,'9.2 Dynamic Analysis',2); add_text(doc,'Example selection: Country = India; City = Delhi; Category = Electronics; Product = Laptop; Date = Last 30 Days. The dashboard must dynamically update:'); [bullet(doc,x) for x in ['Revenue','Profit','Loss','Orders','Sales trends','Product insights','Category insights']]

h(doc,'10. Final Deliverable Requirement')
add_text(doc,'The final solution must include:');
for i,x in enumerate(['Snowflake Bronze Layer','Snowflake Native dbt Silver Layer','Snowflake Native dbt Gold Layer','Normalized relational warehouse schema','Fact and Dimension tables','Data quality validation rules','Date-based filtering system','Interactive Streamlit dashboard'],1): numbered(doc,x)
h(doc,'Final Goal')
add_text(doc,'Build a production-level analytics platform where raw transactional data is stored in Snowflake, transformed through Snowflake Native dbt into structured Silver and Gold analytical models, and consumed through Streamlit to provide interactive business insights for decision-making.')

doc.core_properties.title='E-commerce Analytics Platform Requirements Revision'; doc.core_properties.subject='Snowflake, Snowflake Native dbt, and Streamlit requirements'; doc.core_properties.author='Anblicks'
doc.save(OUT)
print(OUT)
